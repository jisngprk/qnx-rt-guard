"""Parse QNX kernel-trace exports (tracelogger) into a common event model.

Supported inputs (all plain text, no QNX install needed on the host):
1. CSV exported from a trace: columns
   timestamp_us,event,thread,priority,detail
   where event in {RUN, READY, BLOCK, PREEMPT, MSG_SEND, MSG_REPLY,
   INTR, TIMER}. This is the format `qrtguard traceprinter-to-csv`
   produces from `traceprinter` output, and the format the built-in
   demo generator emits.
2. JSONL: one JSON object per line with the same fields.

A real QNX trace is captured on target with e.g.:
    tracelogger -f /tmp/trace.kev -s 5
    traceprinter -f /tmp/trace.kev
and converted with the mapping documented in docs/TRACE_FORMAT.md.
The parser is deliberately strict about timestamps (monotonic) and
lenient about unknown event names (kept, flagged `unknown`).
"""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field


@dataclass
class TraceEvent:
    timestamp_us: int
    event: str
    thread: str
    priority: int
    detail: str = ""

    KNOWN = {"RUN", "READY", "BLOCK", "PREEMPT", "MSG_SEND", "MSG_REPLY",
             "INTR", "TIMER", "MUTEX_LOCK", "MUTEX_UNLOCK"}


@dataclass
class Trace:
    events: list[TraceEvent] = field(default_factory=list)
    source: str = ""
    warnings: list[str] = field(default_factory=list)

    @property
    def duration_us(self) -> int:
        if len(self.events) < 2:
            return 0
        return self.events[-1].timestamp_us - self.events[0].timestamp_us

    @property
    def threads(self) -> list[str]:
        seen: list[str] = []
        for e in self.events:
            if e.thread not in seen:
                seen.append(e.thread)
        return seen


def parse_csv(text: str, source: str = "<csv>") -> Trace:
    tr = Trace(source=source)
    rows = list(csv.DictReader(text.splitlines()))
    if not rows or "timestamp_us" not in (rows[0] or {}):
        raise ValueError("CSV trace needs header: timestamp_us,event,thread,priority,detail")
    prev = -1
    for i, r in enumerate(rows, start=2):
        try:
            ts = int(r["timestamp_us"])
            prio = int(r.get("priority") or 0)
        except ValueError as exc:
            raise ValueError(f"line {i}: bad number: {r}") from exc
        if ts < prev:
            tr.warnings.append(f"line {i}: timestamp went backwards ({prev} -> {ts})")
        prev = max(prev, ts)
        ev = (r.get("event") or "").strip().upper()
        if ev not in TraceEvent.KNOWN:
            tr.warnings.append(f"line {i}: unknown event {ev!r}")
        tr.events.append(TraceEvent(ts, ev, (r.get("thread") or "").strip(),
                                    prio, (r.get("detail") or "").strip()))
    return tr


def parse_jsonl(text: str, source: str = "<jsonl>") -> Trace:
    tr = Trace(source=source)
    for i, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        obj = json.loads(line)
        tr.events.append(TraceEvent(int(obj["timestamp_us"]),
                                    str(obj["event"]).upper(),
                                    str(obj["thread"]), int(obj.get("priority", 0)),
                                    str(obj.get("detail", ""))))
    tr.events.sort(key=lambda e: e.timestamp_us)
    return tr


def load(path: str) -> Trace:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if path.endswith(".jsonl") or path.endswith(".json"):
        return parse_jsonl(text, source=path)
    return parse_csv(text, source=path)


# --- traceprinter output -> Trace -------------------------------------
# Format grounded in the QNX 8.0 docs (traceprinter utility reference +
# "Using traceprinter and interpreting the output", qnx.com):
#   default format string: "t:0x%08c CPU:%02C %-16Z:%-18z"
#   event line:  t:0x<hex cycles> CPU:<nn> <CLASS> :<EVENT> pid:<pid> tid:<tid>
#   header:      TRACE_CYCLES_PER_SEC:: <cycles/sec>  (needed to turn
#                cycle counts into microseconds)
#   e.g.  t:0x4f81e320 CPU:00 THREAD  :THRUNNING     pid:1 tid:1
#   e.g.  t:0x4f854048 CPU:00 THREAD  :THCREATE      pid:1511472 tid:1
#   PROCCREATE_NAME parameters span following lines:
#       ppid:0 / pid:1507375 / name:usr/sbin/tracelogger
# What the default format does NOT carry: thread priorities. The
# converter therefore emits priority 0 (unknown); analyze_trace()
# reports long BLOCK waits from such traces as `long_block` findings
# (not `priority_inversion`) and says so in the message.
_THREAD_EVENT = {
    "THRUNNING": ("RUN", "running"),
    "THREADY": ("READY", "ready"),
    "THSTOPPED": ("BLOCK", "stopped"),
    "THMUTEX": ("BLOCK", "waiting mutex"),
    "THSEND": ("MSG_SEND", "message send"),
    "THRECEIVE": ("BLOCK", "waiting message"),
    "THREPLY": ("MSG_REPLY", "message reply"),
    "THNANOSLEEP": ("BLOCK", "nanosleep"),
    "THCONDVAR": ("BLOCK", "waiting condvar"),
    "THSEM": ("BLOCK", "waiting semaphore"),
    "THSIGSUSPEND": ("BLOCK", "signal suspend"),
    "THSIGWAITINFO": ("BLOCK", "signal wait"),
    "THWAITPAGE": ("BLOCK", "waiting page"),
    "THINTR": ("BLOCK", "waiting interrupt"),
    "THNET_SEND": ("MSG_SEND", "network send"),
    "THNET_REPLY": ("MSG_REPLY", "network reply"),
}
# Lifecycle events carry no scheduling evidence; they are skipped
# (counted, and the count is reported by the CLI).
_SKIP_EVENTS = {"THCREATE", "THDESTROY", "THJOIN"}
_EVENT_RE = re.compile(
    r"^t:0x([0-9a-fA-F]+)\s+CPU:\d+\s+(\S+)\s*:\s*(\S+)(.*)$")
_PID_RE = re.compile(r"\bpid:(\d+)\s+tid:(\d+)")
_CPS_RE = re.compile(r"TRACE_CYCLES_PER_SEC::\s*(\d+)")


def parse_traceprinter(text: str, source: str = "<traceprinter>",
                       cycles_per_sec: int | None = None) -> Trace:
    """Parse `traceprinter` text output into a Trace.

    cycles_per_sec overrides the header value when given. Timestamps
    are normalised so the first event is at 0us. Events the watchdog
    cannot use (lifecycle, kernel calls other than MsgSend/MsgReply,
    unknown classes) are skipped and counted in a warning.
    """
    tr = Trace(source=source)
    cps = cycles_per_sec
    m = _CPS_RE.search(text)
    if cps is None and m:
        cps = int(m.group(1))
    if cps is None or cps <= 0:
        tr.warnings.append(
            "no TRACE_CYCLES_PER_SEC in header; assuming 1 MHz "
            "(timestamps may be wrong — pass --cycles-per-sec)")
        cps = 1_000_000
    proc_names: dict[int, str] = {}
    pending_proc: bool = False  # inside a multi-line PROCCREATE_NAME block
    pending_pid: int | None = None
    raw: list[tuple[int, str, str, str]] = []  # (us, event, thread, detail)
    skipped = 0
    for line in text.splitlines():
        if pending_proc:
            pm = re.match(r"\s*pid:(\d+)\s*$", line)
            if pm:
                pending_pid = int(pm.group(1))
                continue
            nm = re.match(r"\s*name:(.+?)\s*$", line)
            if nm and pending_pid is not None:
                proc_names[pending_pid] = nm.group(1).strip()
                pending_proc, pending_pid = False, None
                continue
            if re.match(r"\s*ppid:", line):
                continue
            pending_proc, pending_pid = False, None  # name line never came
        em = _EVENT_RE.match(line)
        if not em:
            continue
        cycles, cls, event, rest = em.groups()
        cls, event = cls.upper(), event.upper()
        if cls == "PROCESS" and event == "PROCCREATE_NAME":
            pending_proc = True
            pending_pid = None
            continue
        if cls == "CONTROL":
            continue  # TIME / BUFFER housekeeping, no thread evidence
        if cls == "THREAD":
            if event in _SKIP_EVENTS:
                skipped += 1
                continue
            if event not in _THREAD_EVENT:
                tr.warnings.append(f"unknown THREAD event {event}; skipped")
                skipped += 1
                continue
            pm = _PID_RE.search(rest)
            if not pm:
                tr.warnings.append(f"THREAD {event} without pid/tid; skipped")
                skipped += 1
                continue
            pid, tid = int(pm.group(1)), int(pm.group(2))
            name = proc_names.get(pid)
            thread = f"{name}/{tid}" if name else f"pid{pid}/tid{tid}"
            ev, detail = _THREAD_EVENT[event]
            us = int(int(cycles, 16) * 1_000_000 // cps)
            raw.append((us, ev, thread, detail))
            continue
        if cls == "KER_CALL":
            if event.startswith("MSGSEND"):
                pm = _PID_RE.search(rest)
                thread = f"pid{pm.group(1)}/tid{pm.group(2)}" if pm else "unknown"
                raw.append((int(int(cycles, 16) * 1_000_000 // cps),
                            "MSG_SEND", thread, "MsgSend"))
            elif event.startswith("MSGREPLY"):
                pm = _PID_RE.search(rest)
                thread = f"pid{pm.group(1)}/tid{pm.group(2)}" if pm else "unknown"
                raw.append((int(int(cycles, 16) * 1_000_000 // cps),
                            "MSG_REPLY", thread, "MsgReply"))
            else:
                skipped += 1
            continue
        if cls in ("INT_ENTR", "INT_EXIT"):
            us = int(int(cycles, 16) * 1_000_000 // cps)
            raw.append((us, "INTR", "interrupt",
                        "enter" if cls == "INT_ENTR" else "exit"))
            continue
        skipped += 1  # COMM, KER_EXIT, ...: no scheduling evidence
    raw.sort(key=lambda r: r[0])
    t0 = raw[0][0] if raw else 0
    for us, ev, thread, detail in raw:
        tr.events.append(TraceEvent(us - t0, ev, thread, 0, detail))
    if skipped:
        tr.warnings.append(f"skipped {skipped} traceprinter events "
                            "(lifecycle / kernel-call / other classes)")
    return tr
