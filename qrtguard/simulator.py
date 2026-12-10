"""Discrete-event simulator of QNX fixed-priority preemptive scheduling.

Faithful enough to be useful, honest about its limits (see README):
- 1-microsecond tick, single CPU (the QEMU x86_64 target used in the
  demo is modelled as one core; multicore is out of scope for v0.1);
- at every tick the ready job with the highest *effective* priority
  runs; equal priority FIFO runs to completion of its slice;
- a job may hold at most one mutex at a time in the demo scenario;
  while it holds a mutex and a higher-priority job blocks on it, the
  holder inherits the waiter's priority (QNX priority inheritance);
- priority inversion is measured as the time a high-priority job
  waits while a lower-priority job runs *without* an inheritance
  boost covering it — i.e. unbounded inversion. With inheritance
  the wait is bounded by the holder's critical section, reported
  separately as `bounded_blocking_us`.

The simulator is deterministic: same task set + scenario -> same
trace. That makes the watchdog's verdicts reproducible for judges.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import Job, Mutex, Task


@dataclass
class InversionEvent:
    high_task: str
    low_task: str
    mutex: str
    start_us: int
    end_us: int
    bounded: bool  # True if inheritance capped the wait

    @property
    def duration_us(self) -> int:
        return self.end_us - self.start_us


@dataclass
class SimResult:
    jobs: list[Job]
    inversions: list[InversionEvent] = field(default_factory=list)
    timeline: list[tuple[int, str | None]] = field(default_factory=list)  # (us, running task)

    @property
    def deadline_misses(self) -> list[Job]:
        return [j for j in self.jobs if j.missed_deadline]

    @property
    def max_response_us(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for j in self.jobs:
            if j.response_us is not None:
                out[j.task.name] = max(out.get(j.task.name, 0), j.response_us)
        return out

    @property
    def max_jitter_us(self) -> dict[str, int]:
        """Max-min response time per task (release jitter proxy)."""
        resp: dict[str, list[int]] = {}
        for j in self.jobs:
            if j.response_us is not None:
                resp.setdefault(j.task.name, []).append(j.response_us)
        return {k: max(v) - min(v) for k, v in resp.items() if len(v) > 1}


@dataclass
class MutexUse:
    """One critical section in a task's execution: (offset_us, hold_us, mutex)."""
    task_name: str
    offset_us: int
    hold_us: int
    mutex: str


def simulate(tasks: list[Task], horizon_us: int,
             mutex_uses: list[MutexUse] | None = None,
             inheritance: bool = True) -> SimResult:
    """Simulate `tasks` for `horizon_us` microseconds.

    mutex_uses: critical sections; a job entering one locks the mutex
    at release+offset and releases it hold_us later (of its own
    executed time — approximated by wall time while it runs).
    """
    uses = mutex_uses or []
    mutexes: dict[str, Mutex] = {}
    for u in uses:
        mutexes.setdefault(u.mutex, Mutex(u.mutex))

    # release all jobs
    jobs: list[Job] = []
    for t in tasks:
        n = (horizon_us - t.phase_us) // t.period_us + 1
        for i in range(max(n, 0)):
            rel = t.phase_us + i * t.period_us
            if rel < horizon_us:
                jobs.append(Job(task=t, release_us=rel, job_id=i))
    jobs.sort(key=lambda j: (j.release_us, -j.task.priority))

    pending = list(jobs)
    ready: list[Job] = []
    running: Job | None = None
    # per-job critical-section state: {job id: (mutex, remaining_hold_us, entered)}
    cs_state: dict[int, tuple[Mutex, int]] = {}
    inversions: list[InversionEvent] = []
    inv_open: dict[str, InversionEvent] = {}  # high task -> open event
    timeline: list[tuple[int, str | None]] = []
    finished: list[Job] = []
    t = 0
    # executed time per job, to place critical sections
    executed: dict[int, int] = {}

    def use_for(job: Job, exec_us: int) -> MutexUse | None:
        for u in uses:
            if u.task_name == job.task.name and u.offset_us == exec_us:
                return u
        return None

    while t < horizon_us and (pending or ready or running):
        # releases
        while pending and pending[0].release_us <= t:
            ready.append(pending.pop(0))
        # pick highest effective priority ready job (FIFO within priority)
        candidates = ready + ([running] if running else [])
        if not candidates:
            timeline.append((t, None))
            t += 1
            continue
        # effective priority with inheritance
        for j in candidates:
            eff = j.task.priority
            for m in mutexes.values():
                if m.holder is j and m.waiters:
                    eff = max(eff, max(w.task.priority for w in m.waiters)) if inheritance else eff
            j.effective_priority = eff
        candidates.sort(key=lambda j: (-j.effective_priority, j.release_us, j.job_id))
        nxt = candidates[0]
        if running is not nxt:
            if running is not None:
                running.preemptions += 1
                ready.append(running)
            if nxt in ready:
                ready.remove(nxt)
            running = nxt
            if running.started_us is None:
                running.started_us = t
        # critical-section entry?
        ex = executed.get(id(running), 0)
        u = use_for(running, ex)
        if u is not None:
            m = mutexes[u.mutex]
            if m.holder is None:
                m.holder = running
                cs_state[id(running)] = (m, u.hold_us)
            elif m.holder is not running:
                # block: running waits in the mutex queue (NOT in ready),
                # holder (maybe) inherits its priority
                m.waiters.append(running)
                # record inversion: high-priority waiter blocked by low holder
                holder = m.holder
                if holder and running.task.priority > holder.task.priority:
                    key = running.task.name
                    if key not in inv_open:
                        inv_open[key] = InversionEvent(
                            high_task=running.task.name, low_task=holder.task.name,
                            mutex=m.name, start_us=t, end_us=t,
                            bounded=inheritance)
                # remove from running, re-pick next tick (no time passes)
                running.blocked_on = m.name
                running = None
                continue
        # blocked jobs must not be picked
        ready = [j for j in ready if j.blocked_on is None]
        # re-pick if running got blocked above (handled) — run 1 us
        timeline.append((t, running.task.name))
        running.remaining_us -= 1
        executed[id(running)] = ex + 1
        # critical-section countdown
        if id(running) in cs_state:
            m, left = cs_state[id(running)]
            left -= 1
            if left <= 0:
                m.holder = None
                del cs_state[id(running)]
                # unblock first waiter (FIFO): it now owns the mutex
                if m.waiters:
                    w = m.waiters.pop(0)
                    w.blocked_on = None
                    ready.append(w)
                    w_use = next((u for u in uses if u.task_name == w.task.name), None)
                    if w_use is not None:
                        m.holder = w
                        cs_state[id(w)] = (m, w_use.hold_us)
                    # close inversion event for that waiter
                    if w.task.name in inv_open:
                        ev = inv_open.pop(w.task.name)
                        ev.end_us = t + 1
                        inversions.append(ev)
            else:
                cs_state[id(running)] = (m, left)
        if running.remaining_us <= 0:
            running.finished_us = t + 1
            finished.append(running)
            running = None
        t += 1

    # close any still-open inversion events at horizon
    for ev in inv_open.values():
        ev.end_us = horizon_us
        inversions.append(ev)
    # jobs never finished count as missed if horizon passed their deadline
    all_jobs = finished + [j for j in jobs if j not in finished]
    return SimResult(jobs=all_jobs, inversions=inversions, timeline=timeline)
