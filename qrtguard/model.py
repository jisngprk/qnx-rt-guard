"""Task model + QNX scheduling semantics.

QNX Neutrino is a fixed-priority preemptive RTOS. This module models
the semantics the watchdog reasons about (documented in the QNX
Neutrino Programmer's Guide, scheduling chapter):
- priorities 1..255 (higher number = higher priority); FIFO and
  round-robin policies per thread; a running thread is preempted by
  any ready higher-priority thread;
- priority inheritance: a thread holding a mutex is boosted to the
  highest priority of any thread blocked on that mutex;
- sporadic / periodic tasks with period, WCET (worst-case execution
  time), relative deadline and release jitter.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Task:
    name: str
    priority: int          # QNX priority 1..255, higher = more urgent
    period_us: int         # periodic release interval (microseconds)
    wcet_us: int           # worst-case execution time
    deadline_us: int = 0   # relative deadline; 0 == period
    policy: str = "FIFO"   # FIFO or RR
    critical: bool = False  # safety-critical (robotics/medical control loop)
    phase_us: int = 0       # first release offset (lets a low-priority
                            # holder already own a mutex when a high-priority
                            # job arrives — the classic inversion setup)

    def __post_init__(self):
        if not 1 <= self.priority <= 255:
            raise ValueError(f"QNX priority must be 1..255, got {self.priority}")
        if self.period_us <= 0 or self.wcet_us <= 0:
            raise ValueError("period and wcet must be positive")
        if self.wcet_us > self.period_us:
            raise ValueError(f"{self.name}: wcet {self.wcet_us} > period {self.period_us}")
        if self.policy not in ("FIFO", "RR"):
            raise ValueError(f"unknown policy {self.policy}")
        if self.phase_us < 0:
            raise ValueError(f"{self.name}: phase_us must be >= 0, got {self.phase_us}")
        if self.deadline_us == 0:
            object.__setattr__(self, "deadline_us", self.period_us)

    @property
    def utilisation(self) -> float:
        return self.wcet_us / self.period_us


@dataclass
class Job:
    task: Task
    release_us: int
    job_id: int
    remaining_us: int = 0
    started_us: int | None = None
    finished_us: int | None = None
    # priority actually running at (boosted by inheritance)
    effective_priority: int = 0
    blocked_on: str | None = None
    preemptions: int = 0

    def __post_init__(self):
        if self.remaining_us == 0:
            self.remaining_us = self.task.wcet_us
        if self.effective_priority == 0:
            self.effective_priority = self.task.priority

    @property
    def deadline_abs(self) -> int:
        return self.release_us + self.task.deadline_us

    @property
    def response_us(self) -> int | None:
        return None if self.finished_us is None else self.finished_us - self.release_us

    @property
    def missed_deadline(self) -> bool:
        return self.finished_us is not None and self.finished_us > self.deadline_abs


@dataclass
class Mutex:
    """A QNX mutex with priority-inheritance protocol."""
    name: str
    holder: Job | None = None
    waiters: list[Job] = field(default_factory=list)

    def ceiling_priority(self) -> int:
        """Highest priority among holder + waiters (inheritance boost)."""
        prios = [self.holder.task.priority] if self.holder else []
        prios += [w.task.priority for w in self.waiters]
        return max(prios) if prios else 0
