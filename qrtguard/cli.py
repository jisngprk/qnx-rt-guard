"""`qrtguard` command-line interface.

Usage:
    python -m qrtguard demo [--inheritance|--no-inheritance] [--trace-out demo.csv]
    python -m qrtguard loop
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
    trace = load_trace(args.trace)
    report = analyze_trace(trace)
    _print_report(report, f"trace {args.trace}")
    print(f"\nSummary: {json.dumps(report.summary, indent=2)}")
    return 0 if report.verdict.startswith(("PASS", "WARN")) else 1


def cmd_buildfile(args) -> int:
    text = open(args.buildfile, encoding="utf-8").read()
    check = validate_buildfile(text)
    print(f"Buildfile {args.buildfile}: {'OK' if check.ok else 'ISSUES'}")
    for i in check.issues:
        print(f"  - {i}")
    print(f"  info: {check.info}")
    return 0 if check.ok else 1


def cmd_traceprinter(args) -> int:
    try:
        text = open(args.traceprinter, encoding="utf-8").read()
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
        open(args.out, "w", encoding="utf-8").write(out)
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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="qrtguard",
                                description="QNX 8.0 real-time watchdog (host tool)")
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
    t.set_defaults(func=cmd_trace)
    b = sub.add_parser("check-buildfile", help="validate a QNX .build file")
    b.add_argument("buildfile")
    b.set_defaults(func=cmd_buildfile)
    r = sub.add_parser("report", help="run demo scenario and write an HTML report")
    r.add_argument("--out", default="report.html")
    r.set_defaults(func=cmd_report)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
