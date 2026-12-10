"""Built-in demo scenario: the classic priority-inversion story,
told as a medical infusion-pump controller (Robotics & Medical flavour,
but submitted under Developer Tooling & Host Tools).

Threads (QNX priorities — higher number = higher priority):
- sensor (prio 30, period 1000us, WCET 100us, critical): reads the
  pressure sensor every 1 ms.
- control (prio 20, period 5000us, WCET 800us, phase 1000us): computes
  the dose; holds `dose_mutex` for 600us (offset 100us).
- telemetry (prio 15, period 3000us, WCET 600us): unrelated medium-
  priority work — the thread that makes an inversion *unbounded*
  when there is no priority inheritance.
- logger (prio 10, period 5000us, WCET 1900us, phase 0): writes
  telemetry; holds `dose_mutex` for 1800us (offset 50us) — the
  low-priority holder that can block `control`.

Timeline of the inversion (every 5000us): logger starts at t=0 and
takes the mutex at ~t=150. Control is released at t=1000, preempts
logger, and blocks on the mutex at ~t=1100. What happens next is the
whole point of the tool:
- WITH inheritance: logger is boosted to 20, runs ahead of telemetry
  (15), finishes its critical section, control resumes. Bounded wait.
- WITHOUT inheritance: telemetry (15) runs ahead of logger (10),
  so control waits for logger AND for every telemetry job that
  arrives meanwhile. Unbounded wait — and the 1 ms sensor loop is
  the only thing still preempting.
"""
from __future__ import annotations

from .model import Task
from .simulator import MutexUse


def demo_scenario() -> tuple[list[Task], list[MutexUse]]:
    tasks = [
        Task("sensor", priority=30, period_us=1000, wcet_us=100, critical=True),
        Task("control", priority=20, period_us=5000, wcet_us=800, phase_us=1000),
        Task("telemetry", priority=15, period_us=3000, wcet_us=600),
        Task("logger", priority=10, period_us=5000, wcet_us=1900, phase_us=0),
    ]
    uses = [
        MutexUse("control", offset_us=100, hold_us=600, mutex="dose_mutex"),
        MutexUse("logger", offset_us=50, hold_us=1800, mutex="dose_mutex"),
    ]
    return tasks, uses


def render_trace_csv(result, tasks) -> str:
    """Turn a SimResult into the CSV trace format `check-trace` reads.

    Two event sources, both with real QNX priorities (this is the
    phase-2 fix: the old version emitted priority 0 for every event,
    so `analyze_trace` — which only flags BLOCK waits for prio >= 20
    threads — scored the demo trace PASS despite 4 inversions):
    - RUN/PREEMPT on every timeline switch, with the task's priority;
    - BLOCK/RUN pairs for each recorded inversion: the high-priority
      waiter is BLOCKED for exactly the inversion window, so
      `check-trace` flags the same inversion the simulator found.
    PREEMPT (not BLOCK) is used for ordinary preemption, so only real
    mutex waits show up as BLOCK.
    """
    from .simulator import SimResult  # local import: avoids a cycle at module load

    prio = {t.name: t.priority for t in tasks}
    rows: list[tuple[int, int, str]] = []  # (ts, order, csv line)
    prev = None
    for ts, name in result.timeline:
        if name != prev:
            if prev is not None:
                rows.append((ts, 0, f"{ts},PREEMPT,{prev},{prio[prev]},preempted"))
            if name is not None:
                rows.append((ts, 1, f"{ts},RUN,{name},{prio[name]},simulated"))
            prev = name
    for inv in result.inversions:
        rows.append((inv.start_us, 2,
                     f"{inv.start_us},BLOCK,{inv.high_task},{prio[inv.high_task]},"
                     f"waiting {inv.mutex} held by {inv.low_task}"))
        rows.append((inv.end_us, 3,
                     f"{inv.end_us},RUN,{inv.high_task},{prio[inv.high_task]},resumed"))
    rows.sort(key=lambda r: (r[0], r[1]))
    lines = ["timestamp_us,event,thread,priority,detail"]
    lines += [r[2] for r in rows]
    return "\n".join(lines) + "\n"


def write_demo_trace(path: str, inheritance: bool = True) -> str:
    """Simulate the demo scenario and write its CSV trace to `path`."""
    from .simulator import simulate

    tasks, uses = demo_scenario()
    result = simulate(tasks, horizon_us=20_000, mutex_uses=uses,
                      inheritance=inheritance)
    text = render_trace_csv(result, tasks)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path
