"""`qrtguard` command-line interface.

Usage:
    python -m qrtguard demo [--inheritance|--no-inheritance] [--trace-out demo.csv]
    python -m qrtguard loop
    python -m qrtguard timeline [--no-inheritance] [--out timeline.svg]
    python -m qrtguard tour
    python -m qrtguard status
    python -m qrtguard check-trace examples/trace-demo.csv
    python -m qrtguard traceprinter-to-csv trace.txt [--out trace.csv]
    python -m qrtguard check-buildfile target/qnx-demo.build
    python -m qrtguard report --out report.html   (runs demo + writes HTML)

Exit codes: 0 = PASS / WARN (the tool ran and reported); 1 = FAIL verdict
(a critical real-time violation) or buildfile issues or a failed
conversion; 2 = usage / input error. WARN exits 0: it is the tool's
normal output, not a failure — the demo's inheritance-ON run is WARN
by design, and exiting 1 there made a successful demo look broken.

No third-party dependencies; Python 3.10+.
"""
from __future__ import annotations

import argparse
import json
import sys

from .analyze import analyze_sim, analyze_trace
from .buildfile import validate_buildfile
from .demo import demo_scenario, render_trace_csv, write_demo_trace
from .model import Task
from .simulator import MutexUse, simulate
from .timeline import render_ascii, render_svg
from .trace import load as load_trace
from .trace import parse_traceprinter


def _print_report(report, title: str) -> None:
    print(f"\n== {title} ==")
    print(f"Verdict: {report.verdict}")
    for f in report.findings:
        print(f"  [{f.severity.upper():8}] {f.kind}: {f.message}")
        if f.remediation:
            print(f"             fix: {f.remediation}")
    if not report.findings:
        print("  (no findings)")


def cmd_demo(args) -> int:
    tasks, uses = demo_scenario()
    result = simulate(tasks, horizon_us=20_000, mutex_uses=uses,
                      inheritance=args.inheritance)
    report = analyze_sim(result)
    _print_report(report, f"demo scenario (inheritance={'on' if args.inheritance else 'off'})")
    print(f"\nSummary: {json.dumps(report.summary, indent=2)}")
    print(f"Deadline misses: {len(result.deadline_misses)}  "
          f"Inversions: {len(result.inversions)}")
    for inv in result.inversions:
        print(f"  inversion: {inv.high_task} waited {inv.duration_us}us "
              f"(bounded={inv.bounded}) for {inv.low_task} on {inv.mutex}")
    if args.trace_out:
        write_demo_trace(args.trace_out, inheritance=args.inheritance)
        print(f"Trace written: {args.trace_out} "
              f"(run: python3 -m qrtguard check-trace {args.trace_out})")
    return 0 if report.verdict.startswith(("PASS", "WARN")) else 1


def cmd_loop(args) -> int:
    """Autonomous watchdog loop, as code (not just narrative).

    monitor -> detect -> diagnose -> prescribe -> re-verify by
    simulation: run the scenario as configured (inheritance OFF, the
    classic inversion setup); if the verdict is FAIL because of an
    unbounded inversion, apply the prescribed fix (enable priority
    inheritance on the mutex) and re-run to prove the improvement.
    The "fix" here is a re-simulation with the fix applied — the real
    fix is one mutex attribute in target/rt_watchdog.c, and the loop
    shows exactly what it buys before anyone touches the target.
    """
    tasks, uses = demo_scenario()
    before = simulate(tasks, horizon_us=20_000, mutex_uses=uses,
                      inheritance=False)
    rep_before = analyze_sim(before)
    _print_report(rep_before, "loop 1/2: as configured (inheritance OFF)")
    if not rep_before.verdict.startswith("FAIL"):
        print("\nNo critical violation — no fix needed.")
        return 0
    unbounded = [i for i in before.inversions if not i.bounded]
    print(f"\nFix prescribed: enable PTHREAD_PRIO_INHERIT on dose_mutex "
          f"({len(unbounded)} unbounded inversion(s) — see findings above).")
    after = simulate(tasks, horizon_us=20_000, mutex_uses=uses,
                     inheritance=True)
    rep_after = analyze_sim(after)
    _print_report(rep_after, "loop 2/2: after fix (inheritance ON)")
    print(f"\nImprovement: {len(unbounded)} unbounded inversion(s) -> "
          f"{len(after.inversions)} bounded; "
          f"verdict {rep_before.verdict} -> {rep_after.verdict}")
    return 0 if rep_after.verdict.startswith(("PASS", "WARN")) else 1


def cmd_trace(args) -> int:
    try:
        trace = load_trace(args.trace)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"error: cannot load trace: {exc}", file=sys.stderr)
        return 2
    if args.strict:
        # INTR/TIMER are not thread scheduling evidence and need no priority.
        scheduling = [e for e in trace.events if e.event in {
            "RUN", "READY", "BLOCK", "PREEMPT", "MSG_SEND", "MSG_REPLY",
            "MUTEX_LOCK", "MUTEX_UNLOCK"}]
        missing = sorted({e.thread for e in scheduling if not 1 <= e.priority <= 255})
        if not scheduling or missing:
            reason = ("missing/invalid priorities (expected 1..255) for: "
                      + ", ".join(missing)) if missing else "no thread scheduling events"
            print(f"error: strict trace check: {reason}. "
                  "Supply priorities from the thread table; no verdict issued.",
                  file=sys.stderr)
            return 2
    report = analyze_trace(trace)
    _print_report(report, f"trace {args.trace}")
    print(f"\nSummary: {json.dumps(report.summary, indent=2)}")
    return 0 if report.verdict.startswith(("PASS", "WARN")) else 1


def cmd_buildfile(args) -> int:
    with open(args.buildfile, encoding="utf-8") as fh:
        text = fh.read()
    check = validate_buildfile(text)
    print(f"Buildfile {args.buildfile}: {'OK' if check.ok else 'ISSUES'}")
    for i in check.issues:
        print(f"  - {i}")
    print(f"  info: {check.info}")
    return 0 if check.ok else 1


def cmd_traceprinter(args) -> int:
    try:
        with open(args.traceprinter, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"error: cannot read {args.traceprinter}: {exc}", file=sys.stderr)
        return 2
    trace = parse_traceprinter(text, source=args.traceprinter,
                               cycles_per_sec=args.cycles_per_sec)
    lines = ["timestamp_us,event,thread,priority,detail"]
    for e in trace.events:
        lines.append(f"{e.timestamp_us},{e.event},{e.thread},{e.priority},{e.detail}")
    out = "\n".join(lines) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out)
        print(f"Wrote {args.out}")
    else:
        sys.stdout.write(out)
    print(f"Events: {len(trace.events)}  duration: {trace.duration_us}us  "
          f"threads: {', '.join(trace.threads) or '(none)'}", file=sys.stderr)
    for w in trace.warnings:
        print(f"warning: {w}", file=sys.stderr)
    if not trace.events:
        print("error: no usable events found in traceprinter output",
              file=sys.stderr)
        return 1
    return 0


def cmd_report(args) -> int:
    from .report_html import write_html_report
    tasks, uses = demo_scenario()
    result = simulate(tasks, horizon_us=20_000, mutex_uses=uses, inheritance=True)
    report = analyze_sim(result)
    out = write_html_report(report, result, args.out)
    print(f"Wrote {out} — verdict: {report.verdict}")
    return 0


def _simulate_demo(inheritance: bool):
    tasks, uses = demo_scenario()
    result = simulate(tasks, horizon_us=20_000, mutex_uses=uses,
                      inheritance=inheritance)
    return tasks, analyze_sim(result), result


def cmd_timeline(args) -> int:
    tasks, report, result = _simulate_demo(args.inheritance)
    print(f"== timeline (inheritance={'on' if args.inheritance else 'off'}) "
          f"— verdict: {report.verdict} ==")
    print(render_ascii(result, tasks, width=args.width))
    if args.out:
        svg = render_svg(result, tasks)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(f"SVG timeline written: {args.out}")
    return 0


def cmd_status(args) -> int:
    """Honest status: what is verified, by what, and what is not.

    Informational only — always exits 0. Every row names its evidence
    source so a judge can tell a simulator number from a Linux number
    from a number that does not exist yet (QNX timing).
    """
    rows = [
        ("Host tool (simulate / trace / buildfile / report)", "VERIFIED",
         "45 unit tests, `make verify` — this VM, no QNX install"),
        ("Demo numbers (4 inversions, 1050–1650us bounded)", "VERIFIED",
         "simulator, deterministic — `qrtguard demo` reproduces them"),
        ("Demo trace -> check-trace flags the same 4 inversions", "VERIFIED",
         "simulator-derived CSV, configured priorities (not measured)"),
        ("traceprinter converter (fixture)", "VERIFIED",
         "fixture from QNX 8.0 traceprinter docs; real output untested"),
        ("Target agent message passing (200/200, 0 late)", "VERIFIED*",
         "Linux host stub only; 0 late means 0 sequence mismatches"),
        ("Target agent on QNX 8.0 (qcc + QEMU)", "NOT YET VERIFIED",
         "needs Park's myQNX account + SDP 8.0 — see docs/QEMU.md"),
        ("Real tracelogger trace through the analyser", "NOT YET VERIFIED",
         "needs the QEMU run first"),
        ("Demo video (<3 min, YouTube public)", "NOT YET MADE",
         "script in docs/DEMO_SCRIPT.md; Version B recordable today"),
        ("Public code repo (GitHub)", "NOT YET PUSHED",
         "local git ready (jisngprk/qnx-rt-guard); Park creates the repo"),
        ("Devpost submission", "NOT YET SUBMITTED",
         "draft guide in docs/SUBMISSION.md; deadline 2026-12-16 04:00 KST"),
    ]
    print("== QNX RT-Guard — honest status ==")
    print(f"{'Check':58} {'Status':18} Evidence")
    for check, status, evidence in rows:
        print(f"{check:58} {status:18} {evidence}")
    print("\n* Linux timing is never QNX timing: the smoke build proves the")
    print("  MsgSend/MsgReceive/MsgReply sequence, not QNX kernel behaviour or timing.")
    return 0


def cmd_tour(args) -> int:
    """Guided 5-minute walkthrough for a judge (or for the video).

    Non-interactive and deterministic: every step prints what to look
    at and why, runs the real command's logic in-process, and ends
    with the honest status block. Exit 0 — the tour itself succeeding
    is not a verdict on the thread set (the demo OFF run is FAIL
    by design, and that is the point).
    """
    print("== QNX RT-Guard — guided tour (about 5 minutes) ==\n")
    print("Step 1 — the question.")
    print("  An infusion-pump controller: sensor (prio 30, 1 ms), control")
    print("  (prio 20), telemetry (prio 15), logger (prio 10). Only control")
    print("  and logger share dose_mutex. Will control meet its deadline — and if")
    print("  not, which thread is in its way?\n")
    print("Step 2 — without priority inheritance: it fails.")
    _, rep_off, _ = _simulate_demo(False)
    print(f"  Verdict: {rep_off.verdict}")
    for f in rep_off.findings:
        if f.kind == "priority_inversion":
            print(f"  {f.message}")
    print("  Look at: 4 waits, all 1650us, all UNBOUNDED — telemetry keeps")
    print("  delaying the holder. UNBOUNDED labels missing inheritance;")
    print("  this finite run has zero deadline misses, not an infinite wait.\n")
    print("Step 3 — one mutex attribute fixes it (inheritance ON).")
    tasks, rep_on, result_on = _simulate_demo(True)
    print(f"  Verdict: {rep_on.verdict}")
    print("  Look at: the same 4 waits are now 1050–1650us and BOUNDED by")
    print("  the critical section. Run `python3 -m qrtguard loop` to see the tool")
    print("  prescribe this fix itself and re-verify it.\n")
    print("Step 4 — see it, don't just read the number (timeline).")
    print(render_ascii(result_on, tasks, width=100))
    print("  Look at: in each marked window control (x) is blocked")
    print("  while logger holds the mutex (# running, m when preempted). With inheritance on,")
    print("  telemetry never cuts in front of the holder.\n")
    print("Step 5 — recover the four wait windows from simulator-derived CSV.")
    # In-memory: render the demo trace CSV and parse it directly —
    # no temp file, so the tour works even when /tmp is full
    # (Loop 3: /tmp filled by other agents broke the tour's
    # TemporaryDirectory step).
    from .demo import render_trace_csv
    from .trace import parse_csv
    trace = parse_csv(render_trace_csv(result_on, tasks))
    rep_trace = analyze_trace(trace)
    print(f"  check-trace on the demo trace: {rep_trace.verdict} — "
          f"{len(rep_trace.findings)} finding(s), same 4 inversions.\n")
    print("  Trace findings are wait evidence; simulator jitter findings are not reproduced.\n")
    print("Step 6 — a report a teammate can read.")
    # Deterministic path (not a TemporaryDirectory): the tour output
    # must be reproducible verbatim — a random /tmp/tmpXXXX path in
    # the transcript would differ on every run (Loop 3 finding).
    # Fall back to /var/tmp if /tmp is full (other agents filled the
    # 512 MB tmpfs on 2026-12-11; the tour must not die for that).
    from .report_html import write_html_report
    try:
        out = "/tmp/qrtguard-tour-report.html"
        write_html_report(rep_on, result_on, out)
    except OSError:
        out = "/var/tmp/qrtguard-tour-report.html"
        write_html_report(rep_on, result_on, out)
    print(f"  HTML report written ({out}) — verdict, SVG timeline,")
    print("  findings with a concrete fix each, and an honest")
    print("  'what this report is / is not' box.\n")
    print("Step 7 — what is NOT verified yet (read this before judging).")
    print("  qcc compile + QEMU run need Park's myQNX account and SDP 8.0;")
    print("  until then every timing number here is a simulator number,")
    print("  labelled as one. `python3 -m qrtguard status` lists each check with its")
    print("  evidence source. The Linux smoke build proves only the")
    print("  message-passing sequence (200/200, 0 late) — never QNX timing.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="qrtguard",
                                description="QNX 8.0 scheduling watchdog (host tool)")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="run the built-in priority-inversion demo scenario")
    d.add_argument("--inheritance", dest="inheritance", action="store_true", default=True)
    d.add_argument("--no-inheritance", dest="inheritance", action="store_false")
    d.add_argument("--trace-out", default=None,
                   help="also write the simulated trace as CSV (check it with check-trace)")
    d.set_defaults(func=cmd_demo)
    lp = sub.add_parser("loop",
                        help="autonomous watchdog loop: detect, prescribe a fix, re-verify")
    lp.set_defaults(func=cmd_loop)
    tp = sub.add_parser("traceprinter-to-csv",
                        help="convert traceprinter text output to the CSV trace format")
    tp.add_argument("traceprinter")
    tp.add_argument("--out", default=None, help="output CSV path (default: stdout)")
    tp.add_argument("--cycles-per-sec", type=int, default=None,
                    help="override TRACE_CYCLES_PER_SEC from the file header")
    tp.set_defaults(func=cmd_traceprinter)
    t = sub.add_parser("check-trace", help="analyse a QNX trace CSV/JSONL export")
    t.add_argument("trace")
    t.add_argument("--strict", action="store_true",
                   help="require priorities 1..255 on every scheduling event; exit 2 otherwise")
    t.set_defaults(func=cmd_trace)
    b = sub.add_parser("check-buildfile", help="validate a QNX .build file")
    b.add_argument("buildfile")
    b.set_defaults(func=cmd_buildfile)
    r = sub.add_parser("report", help="run demo scenario and write an HTML report")
    r.add_argument("--out", default="report.html")
    r.set_defaults(func=cmd_report)
    tl = sub.add_parser("timeline",
                        help="ASCII schedule timeline (SVG with --out) — see the inversion")
    tl.add_argument("--inheritance", dest="inheritance", action="store_true", default=True)
    tl.add_argument("--no-inheritance", dest="inheritance", action="store_false")
    tl.add_argument("--width", type=int, default=100, help="ASCII columns (default 100)")
    tl.add_argument("--out", default=None, help="also write an SVG timeline to this file")
    tl.set_defaults(func=cmd_timeline)
    tr = sub.add_parser("tour", help="guided 5-minute walkthrough for a judge")
    tr.set_defaults(func=cmd_tour)
    st = sub.add_parser("status", help="honest status: verified vs not-yet-verified, with evidence")
    st.set_defaults(func=cmd_status)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
