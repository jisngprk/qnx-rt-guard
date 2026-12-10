"""Watchdog analysis: turn a Trace (or SimResult) into findings.

Findings are the product: each one names the thread/task, the time
window, the measured number, the QNX rule it violates, and a concrete
remediation the developer can apply (re-prioritise, shorten the
critical section, use priority inheritance / ceiling, split the job).
Severity: critical = safety deadline missed; warning = jitter or
bounded inversion above budget; info = everything else notable.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .simulator import SimResult
from .trace import Trace


@dataclass
class Finding:
    severity: str  # critical | warning | info
    kind: str  # deadline_miss | jitter | priority_inversion | starvation
               # | long_block | unknown_event
    subject: str
    message: str
    measured_us: int | None = None
    budget_us: int | None = None
    remediation: str = ""
    at_us: int | None = None


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    @property
    def verdict(self) -> str:
        if any(f.severity == "critical" for f in self.findings):
            return "FAIL — critical real-time violation"
        if any(f.severity == "warning" for f in self.findings):
            return "WARN — real-time budget at risk"
        return "PASS — within real-time budget"

    def to_dict(self) -> dict:
        return {"verdict": self.verdict, "summary": self.summary,
                "findings": [f.__dict__ for f in self.findings]}


def analyze_sim(result: SimResult, jitter_budget_us: int = 500,
                inversion_budget_us: int = 1000) -> Report:
    findings: list[Finding] = []
    for job in result.deadline_misses:
        findings.append(Finding(
            "critical", "deadline_miss", job.task.name,
            f"{job.task.name} job #{job.job_id} finished at {job.finished_us}us, "
            f"deadline was {job.deadline_abs}us "
            f"(overrun {job.finished_us - job.deadline_abs}us).",
            measured_us=job.finished_us - job.deadline_abs,
            budget_us=0, at_us=job.deadline_abs,
            remediation=("Raise its priority, shorten its WCET (split work, "
                         "move logging off the critical path), or lengthen its "
                         "period/deadline after a schedulability re-check.")))
    for name, jit in result.max_jitter_us.items():
        if jit > jitter_budget_us:
            findings.append(Finding(
                "warning", "jitter", name,
                f"{name} response-time jitter {jit}us exceeds budget {jitter_budget_us}us.",
                measured_us=jit, budget_us=jitter_budget_us,
                remediation=("Look for aperiodic interference (interrupts, "
                             "low-priority work holding a shared mutex); consider "
                             "SCHED_SPORADIC or isolating the thread on its own core.")))
    for inv in result.inversions:
        if inv.duration_us > inversion_budget_us:
            findings.append(Finding(
                "critical" if not inv.bounded else "warning",
                "priority_inversion", inv.high_task,
                f"{inv.high_task} waited {inv.duration_us}us for {inv.low_task} "
                f"holding {inv.mutex} "
                f"({'bounded by priority inheritance' if inv.bounded else 'UNBOUNDED — no inheritance'}).",
                measured_us=inv.duration_us, budget_us=inversion_budget_us,
                at_us=inv.start_us,
                remediation=("Enable priority inheritance on the mutex "
                             "(pthread_mutexattr_setprotocol PTHREAD_PRIO_INHERIT), "
                             "shorten the critical section, or use a priority-ceiling "
                             "mutex so the holder runs at the ceiling while it holds the lock.")))
        elif inv.duration_us > 0:
            findings.append(Finding(
                "info", "priority_inversion", inv.high_task,
                f"{inv.high_task} blocked {inv.duration_us}us on {inv.mutex} "
                f"(bounded by inheritance).",
                measured_us=inv.duration_us, budget_us=inversion_budget_us, at_us=inv.start_us,
                remediation="Within budget; keep the critical section short."))
    # starvation: a job that never ran
    for job in result.jobs:
        if job.finished_us is None and job.started_us is None:
            findings.append(Finding(
                "warning", "starvation", job.task.name,
                f"{job.task.name} job #{job.job_id} released at {job.release_us}us never ran.",
                at_us=job.release_us,
                remediation="Check for a higher-priority runaway thread or a deadlock."))
    summary = {
        "jobs": len(result.jobs),
        "deadline_misses": len(result.deadline_misses),
        "inversions": len(result.inversions),
        "max_response_us": result.max_response_us,
        "max_jitter_us": result.max_jitter_us,
    }
    return Report(findings=findings, summary=summary)


def analyze_trace(trace: Trace, jitter_budget_us: int = 500) -> Report:
    """Heuristic analysis of a real (or demo) trace export.

    Without a full schedule model this is intentionally conservative:
    it reports what the trace *shows* (long BLOCK waits for a
    high-priority thread, RUN gaps) rather than inferring a root cause
    it cannot prove. Anything it flags is labelled with the evidence.
    """
    findings: list[Finding] = []
    # longest BLOCK per thread
    block_start: dict[str, int] = {}
    block_prio: dict[str, int] = {}
    for e in trace.events:
        if e.event == "BLOCK":
            block_start.setdefault(e.thread, e.timestamp_us)
            block_prio.setdefault(e.thread, e.priority)
        elif e.event in ("RUN", "READY") and e.thread in block_start:
            waited = e.timestamp_us - block_start.pop(e.thread)
            prio = block_prio.pop(e.thread, e.priority)
            if waited <= jitter_budget_us:
                continue
            if prio >= 20:
                findings.append(Finding(
                    "warning", "priority_inversion", e.thread,
                    f"{e.thread} (prio {prio}) was BLOCKED for {waited}us "
                    f"before becoming {e.event}. Evidence: trace events only — "
                    f"confirm the blocker with tracelogger + the mutex holder.",
                    measured_us=waited, budget_us=jitter_budget_us, at_us=e.timestamp_us,
                    remediation="Inspect which thread held the resource in that window; "
                                "see analyze_sim() remediation for the fix."))
            else:
                # traceprinter exports carry no thread priority (see
                # docs/TRACE_FORMAT.md), so a long wait cannot be
                # called a priority inversion — report it as evidence.
                findings.append(Finding(
                    "warning", "long_block", e.thread,
                    f"{e.thread} was BLOCKED for {waited}us before becoming "
                    f"{e.event} (thread priority unknown in this trace, so "
                    f"this is NOT labelled a priority inversion). Evidence: "
                    f"trace events only.",
                    measured_us=waited, budget_us=jitter_budget_us, at_us=e.timestamp_us,
                    remediation="Re-export the trace with priorities (CSV from "
                                "the simulator, or annotate the trace with the "
                                "thread table) and re-run to get a verdict."))
    for w in trace.warnings:
        findings.append(Finding("info", "unknown_event", trace.source, w,
                                remediation="Clean the trace export and re-run."))
    summary = {"events": len(trace.events), "duration_us": trace.duration_us,
               "threads": trace.threads, "warnings": len(trace.warnings)}
    return Report(findings=findings, summary=summary)
