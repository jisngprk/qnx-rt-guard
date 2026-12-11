"""Tests for qrtguard — stdlib unittest, no third-party deps."""
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from qrtguard.analyze import analyze_sim, analyze_trace
from qrtguard.buildfile import validate_buildfile
from qrtguard.cli import main as cli_main
from qrtguard.demo import demo_scenario, render_trace_csv, write_demo_trace
from qrtguard.model import Job, Task
from qrtguard.report_html import write_html_report
from qrtguard.simulator import MutexUse, simulate
from qrtguard.timeline import render_ascii, render_svg
from qrtguard.trace import parse_csv, parse_jsonl, parse_traceprinter

ROOT = os.path.join(os.path.dirname(__file__), "..")


class TestModel(unittest.TestCase):
    def test_priority_range(self):
        with self.assertRaises(ValueError):
            Task("x", priority=300, period_us=1000, wcet_us=100)
        with self.assertRaises(ValueError):
            Task("x", priority=10, period_us=1000, wcet_us=2000)

    def test_utilisation(self):
        self.assertAlmostEqual(Task("a", 10, 1000, 250).utilisation, 0.25)

    def test_deadline_defaults_to_period(self):
        self.assertEqual(Task("a", 10, 1000, 250).deadline_us, 1000)

    def test_bad_policy_and_phase_rejected(self):
        with self.assertRaises(ValueError):
            Task("a", 10, 1000, 100, policy="EDF")
        with self.assertRaises(ValueError):
            Task("a", 10, 1000, 100, phase_us=-5)


class TestSimulator(unittest.TestCase):
    def test_no_inversion_without_shared_mutex(self):
        tasks = [Task("hi", 30, 1000, 100), Task("lo", 10, 2000, 200)]
        r = simulate(tasks, 10_000)
        self.assertEqual(r.deadline_misses, [])
        self.assertEqual(r.inversions, [])

    def test_inversion_detected_and_bounded_by_inheritance(self):
        tasks, uses = demo_scenario()
        r_on = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        r_off = simulate(tasks, 20_000, mutex_uses=uses, inheritance=False)
        # With inheritance the wait is bounded by the holder's critical
        # section (<= 800us + slack); without it, it can be longer.
        # At minimum both runs must detect the inversion at all.
        self.assertTrue(len(r_on.inversions) + len(r_off.inversions) > 0)
        if r_on.inversions:
            self.assertTrue(all(i.bounded for i in r_on.inversions))

    def test_inheritance_bounds_the_wait(self):
        tasks, uses = demo_scenario()
        r_on = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        r_off = simulate(tasks, 20_000, mutex_uses=uses, inheritance=False)
        self.assertEqual(len(r_on.inversions), 4)
        self.assertEqual(len(r_off.inversions), 4)
        self.assertTrue(all(i.bounded for i in r_on.inversions))
        self.assertTrue(all(not i.bounded for i in r_off.inversions))
        # Bounded waits are capped by the 1800us critical section plus
        # the sensor's 100us slices; unbounded waits are not shorter.
        self.assertEqual(sorted(i.duration_us for i in r_on.inversions),
                         [1050, 1050, 1650, 1650])
        self.assertEqual(sorted(i.duration_us for i in r_off.inversions),
                         [1650, 1650, 1650, 1650])

    def test_deadline_miss_is_flagged(self):
        # Overloaded task set: utilisation > 1 guarantees misses.
        tasks = [Task("a", 20, 1000, 900), Task("b", 10, 1000, 900)]
        r = simulate(tasks, 10_000)
        self.assertTrue(len(r.deadline_misses) > 0)
        report = analyze_sim(r)
        self.assertTrue(any(f.kind == "deadline_miss" and f.severity == "critical"
                            for f in report.findings))
        self.assertTrue(report.verdict.startswith("FAIL"))

    def test_simulation_is_deterministic(self):
        tasks, uses = demo_scenario()
        r1 = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        r2 = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        self.assertEqual(r1.timeline, r2.timeline)
        self.assertEqual([(i.start_us, i.duration_us) for i in r1.inversions],
                         [(i.start_us, i.duration_us) for i in r2.inversions])

    def test_starvation_is_flagged(self):
        # A job that never ran at all (hand-built result).
        task = Task("stuck", 10, 1000, 100)
        job = Job(task=task, release_us=0, job_id=0)
        from qrtguard.simulator import SimResult
        report = analyze_sim(SimResult(jobs=[job]))
        self.assertTrue(any(f.kind == "starvation" for f in report.findings))

    def test_report_to_dict_round_trips(self):
        tasks, uses = demo_scenario()
        r = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        d = analyze_sim(r).to_dict()
        self.assertEqual(d["summary"]["inversions"], 4)
        self.assertEqual(d["verdict"], analyze_sim(r).verdict)


class TestTrace(unittest.TestCase):
    def test_parse_csv_and_long_block_flagged(self):
        csv_text = ("timestamp_us,event,thread,priority,detail\n"
                    "0,RUN,sensor,30,\n"
                    "100,BLOCK,sensor,30,waiting mutex\n"
                    "2000,RUN,sensor,30,resumed\n")
        tr = parse_csv(csv_text)
        self.assertEqual(tr.duration_us, 2000)
        rep = analyze_trace(tr, jitter_budget_us=500)
        self.assertTrue(any(f.kind == "priority_inversion" for f in rep.findings))

    def test_backwards_timestamp_warned(self):
        csv_text = ("timestamp_us,event,thread,priority,detail\n"
                    "1000,RUN,a,10,\n500,RUN,a,10,\n")
        tr = parse_csv(csv_text)
        self.assertTrue(tr.warnings)

    def test_unknown_event_warned_not_dropped(self):
        csv_text = ("timestamp_us,event,thread,priority,detail\n"
                    "0,FOO,a,10,\n100,RUN,a,10,\n")
        tr = parse_csv(csv_text)
        self.assertEqual(len(tr.events), 2)
        self.assertTrue(any("FOO" in w for w in tr.warnings))

    def test_parse_jsonl_sorted(self):
        text = ('{"timestamp_us": 200, "event": "RUN", "thread": "a", "priority": 10}\n'
                '{"timestamp_us": 0, "event": "RUN", "thread": "a", "priority": 10}\n')
        tr = parse_jsonl(text)
        self.assertEqual([e.timestamp_us for e in tr.events], [0, 200])

    def test_long_block_without_priority_is_not_an_inversion(self):
        # traceprinter exports carry no priority: a long BLOCK must be
        # reported as evidence, never labelled a priority inversion.
        csv_text = ("timestamp_us,event,thread,priority,detail\n"
                    "0,RUN,a,0,\n100,BLOCK,a,0,waiting mutex\n"
                    "2000,RUN,a,0,resumed\n")
        rep = analyze_trace(parse_csv(csv_text), jitter_budget_us=500)
        self.assertTrue(any(f.kind == "long_block" for f in rep.findings))
        self.assertFalse(any(f.kind == "priority_inversion" for f in rep.findings))


class TestDemoTrace(unittest.TestCase):
    def test_demo_trace_round_trips_and_flags_inversion(self):
        # Phase-2 fix: the demo trace must carry real priorities so
        # check-trace flags the same inversion the simulator found.
        tasks, uses = demo_scenario()
        result = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        csv_text = render_trace_csv(result, tasks)
        tr = parse_csv(csv_text)
        self.assertEqual(tr.threads, ["sensor", "telemetry", "logger", "control"])
        self.assertTrue(all(e.priority in (10, 15, 20, 30) for e in tr.events))
        blocks = [e for e in tr.events if e.event == "BLOCK"]
        self.assertEqual(len(blocks), 4)
        self.assertTrue(all(e.thread == "control" and e.priority == 20
                            for e in blocks))
        rep = analyze_trace(tr, jitter_budget_us=500)
        invs = [f for f in rep.findings if f.kind == "priority_inversion"]
        self.assertEqual(len(invs), 4)
        self.assertTrue(all(f.measured_us in (1050, 1650) for f in invs))

    def test_write_demo_trace_cli(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "demo.csv")
            write_demo_trace(out, inheritance=True)
            self.assertTrue(os.path.getsize(out) > 0)
            with open(out) as fh:
                self.assertIn("control,20", fh.read())


class TestTraceprinter(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "examples", "traceprinter-sample.txt")) as fh:
            self.text = fh.read()

    def test_fixture_converts_with_real_timestamps(self):
        tr = parse_traceprinter(self.text, source="fixture")
        # cycles == us here (TRACE_CYCLES_PER_SEC 1,000,000), t0 = 1000
        self.assertEqual(tr.duration_us, 4000)
        self.assertEqual([e.timestamp_us for e in tr.events],
                         [0, 0, 1000, 2000, 3000, 4000])
        self.assertEqual([e.event for e in tr.events],
                         ["READY", "RUN", "BLOCK", "RUN", "RUN", "BLOCK"])
        self.assertIn("proc/boot/rt_watchdog/2", tr.threads)
        self.assertTrue(all(e.priority == 0 for e in tr.events))

    def test_fixture_long_block_is_evidence_not_inversion(self):
        tr = parse_traceprinter(self.text, source="fixture")
        rep = analyze_trace(tr, jitter_budget_us=500)
        self.assertTrue(any(f.kind == "long_block" for f in rep.findings))
        self.assertFalse(any(f.kind == "priority_inversion" for f in rep.findings))

    def test_missing_cycles_per_sec_warns(self):
        tr = parse_traceprinter("t:0x000003e8 CPU:00 THREAD  :THRUNNING pid:1 tid:1\n")
        self.assertTrue(any("TRACE_CYCLES_PER_SEC" in w for w in tr.warnings))
        self.assertEqual(len(tr.events), 1)

    def test_empty_output_has_no_events(self):
        tr = parse_traceprinter("TRACEPRINTER version 1.02\n")
        self.assertEqual(tr.events, [])


class TestBuildfile(unittest.TestCase):
    def test_demo_buildfile_passes(self):
        path = os.path.join(os.path.dirname(__file__), "..", "target", "qnx-demo.build")
        with open(path) as fh:
            text = fh.read()
        check = validate_buildfile(text)
        self.assertTrue(check.ok, check.issues)
        # The image must auto-start the watchdog at boot (EVALUATION §3.4).
        self.assertIn("/proc/boot/rt_watchdog", text)

    def test_empty_buildfile_fails(self):
        self.assertFalse(validate_buildfile("hello world").ok)

    def test_missing_libc_and_home_path_flagged(self):
        text = ("# QNX SDP 8.0 qemu x86_64\n"
                "[virtual=x86_64,elf] .bootstrap = {\n"
                " startup-x86_64\n procnto-smp-instr\n}\n"
                "/home/alice/rt_watchdog\n")
        check = validate_buildfile(text)
        self.assertFalse(check.ok)
        self.assertTrue(any("libc" in i for i in check.issues))
        self.assertTrue(any("/home/" in i for i in check.issues))


class TestReportHtml(unittest.TestCase):
    def test_report_html_contains_verdict(self):
        tasks, uses = demo_scenario()
        result = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        report = analyze_sim(result)
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "r.html")
            write_html_report(report, result, out)
            with open(out) as fh:
                html = fh.read()
        self.assertIn("WARN", html)
        self.assertIn("control", html)
        self.assertIn("1650us", html)


class TestTimeline(unittest.TestCase):
    def _result(self, inheritance=True):
        tasks, uses = demo_scenario()
        return tasks, simulate(tasks, 20_000, mutex_uses=uses,
                               inheritance=inheritance)

    def test_ascii_marks_inversion_windows(self):
        tasks, result = self._result()
        text = render_ascii(result, tasks, width=100)
        # all four lanes present, highest priority first
        self.assertLess(text.index("sensor"), text.index("control"))
        self.assertIn("x", text)  # blocked high-priority waiter
        self.assertIn("m", text)  # mutex holder inside the window
        self.assertIn("Inversion: control waited 1650us (1200–2850us)",
                      text)
        self.assertIn("Inversion: control waited 1050us (6200–7250us)",
                      text)
        self.assertIn("bounded by inheritance", text)

    def test_ascii_legend_explains_cpu_row_letters(self):
        tasks, result = self._result()
        text = render_ascii(result, tasks, width=100)
        self.assertIn("CPU row:", text)
        self.assertIn("s sensor", text)

    def test_ascii_no_inheritance_is_unbounded(self):
        tasks, result = self._result(inheritance=False)
        text = render_ascii(result, tasks, width=60)
        self.assertIn("UNBOUNDED", text)
        self.assertNotIn("bounded by inheritance", text)

    def test_svg_has_lanes_and_inversion_spans(self):
        tasks, result = self._result()
        svg = render_svg(result, tasks)
        self.assertIn("<svg", svg)
        for name in ("sensor", "control", "telemetry", "logger"):
            self.assertIn(name, svg)
        self.assertIn("inversion 1650us bounded", svg)
        # no JavaScript, no external references
        self.assertNotIn("<script", svg)
        self.assertNotIn("http://", svg.replace("http://www.w3.org", ""))

    def test_timeline_cli_and_svg_out(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "tl.svg")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(["timeline", "--out", out])
            self.assertEqual(rc, 0)
            self.assertIn("bounded by inheritance", buf.getvalue())
            self.assertTrue(os.path.exists(out))
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(["timeline", "--no-inheritance"])
            self.assertEqual(rc2, 0)
            self.assertIn("UNBOUNDED", buf2.getvalue())


class TestTourAndStatus(unittest.TestCase):
    def test_tour_exits_0_and_covers_all_steps(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["tour"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        for step in ("Step 1", "Step 2", "Step 3", "Step 4",
                     "Step 5", "Step 6", "Step 7"):
            self.assertIn(step, out)
        self.assertIn("FAIL — critical real-time violation", out)
        self.assertIn("NOT verified yet", out)

    def test_tour_report_path_is_deterministic(self):
        # Loop 3: tour used to print a random /tmp/tmpXXXX path, so the
        # transcript differed on every run. Same path twice, no tmpXXXX.
        outs = []
        for _ in range(2):
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(cli_main(["tour"]), 0)
            outs.append(buf.getvalue())
        self.assertIn("qrtguard-tour-report.html", outs[0])
        self.assertEqual(outs[0], outs[1])
        self.assertNotIn("/tmp/tmp", outs[0])

    def test_tour_timeline_matches_standalone_timeline_width(self):
        # Loop 3: tour rendered width=80 while `timeline` defaults to
        # 100, so the two pictures disagreed. Compare the CPU row.
        buf = io.StringIO()
        with redirect_stdout(buf):
            cli_main(["tour"])
        tour_cpu = [l for l in buf.getvalue().splitlines()
                    if l.startswith("CPU")][0]
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            cli_main(["timeline"])
        tl_cpu = [l for l in buf2.getvalue().splitlines()
                  if l.startswith("CPU")][0]
        self.assertEqual(tour_cpu, tl_cpu)

    def test_status_exits_0_and_labels_unverified(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["status"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("NOT YET VERIFIED", out)
        self.assertIn("QEMU", out)
        self.assertIn("VERIFIED", out)
        self.assertIn("Linux timing is never QNX timing", out)
        # Loop 3: status said "31+ unit tests" after the suite grew to 41.
        self.assertIn("45 unit tests", out)
        self.assertNotIn("31", out)

    def test_report_html_embeds_svg_timeline_and_honesty_box(self):
        tasks, uses = demo_scenario()
        result = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
        report = analyze_sim(result)
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "r.html")
            write_html_report(report, result, out)
            with open(out) as fh:
                html = fh.read()
        self.assertIn("<svg", html)
        self.assertIn("What this report is", html)
        self.assertIn("inversion 1650us bounded", html)


class TestCli(unittest.TestCase):
    def test_demo_trace_out_and_check_trace(self):
        with tempfile.TemporaryDirectory() as td:
            csv_path = os.path.join(td, "demo.csv")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(["demo", "--trace-out", csv_path])
            self.assertEqual(rc, 0)  # WARN verdict exits 0 (normal output)
            self.assertTrue(os.path.exists(csv_path))
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(["check-trace", csv_path])
            self.assertEqual(rc2, 0)
            self.assertIn("priority_inversion", buf2.getvalue())

    def test_demo_no_inheritance_exits_1(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["demo", "--no-inheritance"])
        self.assertEqual(rc, 1)  # FAIL verdict exits 1
        self.assertIn("FAIL", buf.getvalue())

    def test_loop_detects_prescribes_and_reverifies(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["loop"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("loop 1/2", out)
        self.assertIn("Fix prescribed", out)
        self.assertIn("loop 2/2", out)
        self.assertIn("4 unbounded inversion(s) -> 4 bounded", out)

    def test_traceprinter_to_csv_cli(self):
        src = os.path.join(ROOT, "examples", "traceprinter-sample.txt")
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "t.csv")
            rc = cli_main(["traceprinter-to-csv", src, "--out", out])
            self.assertEqual(rc, 0)
            with open(out) as fh:
                lines = fh.read().splitlines()
            self.assertEqual(lines[0], "timestamp_us,event,thread,priority,detail")
            self.assertEqual(len(lines), 7)  # header + 6 events

    def test_check_buildfile_exit_codes(self):
        good = os.path.join(ROOT, "target", "qnx-demo.build")
        self.assertEqual(cli_main(["check-buildfile", good]), 0)
        with tempfile.NamedTemporaryFile("w", suffix=".build", delete=False) as fh:
            fh.write("hello world")
            bad = fh.name
        try:
            self.assertEqual(cli_main(["check-buildfile", bad]), 1)
        finally:
            os.unlink(bad)


class TestStrictTrace(unittest.TestCase):
    def run_trace(self, text, suffix=".csv", strict=True):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "trace" + suffix)
            with open(path, "w") as fh:
                fh.write(text)
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = cli_main(["check-trace", path] + (["--strict"] if strict else []))
            return rc, out.getvalue(), err.getvalue()

    def test_strict_accepts_demo_and_interrupts(self):
        with open(os.path.join(ROOT, "examples/trace-demo.csv")) as fh:
            text = fh.read()
        rc, out, err = self.run_trace(text + "20000,INTR,interrupt,0,enter\n")
        self.assertEqual(rc, 0)
        self.assertEqual(out.count("] priority_inversion:"), 4)
        self.assertEqual(err, "")

    def test_strict_rejects_missing_partial_and_invalid_priorities(self):
        for priority in ("", "0", "-1", "256"):
            with self.subTest(priority=priority):
                rc, out, err = self.run_trace(
                    "timestamp_us,event,thread,priority,detail\n"
                    f"0,BLOCK,control,{priority},mutex\n1000,RUN,control,20,resumed\n")
                self.assertEqual(rc, 2)
                self.assertNotIn("Verdict:", out)
                self.assertIn("control", err)
        rc, _, _ = self.run_trace("timestamp_us,event,thread\n0,RUN,control\n")
        self.assertEqual(rc, 2)

    def test_strict_jsonl_and_empty_trace(self):
        for text in ('', '{"timestamp_us":0,"event":"RUN","thread":"control"}\n'):
            self.assertEqual(self.run_trace(text, ".jsonl")[0], 2)
        self.assertEqual(self.run_trace(
            '{"timestamp_us":0,"event":"RUN","thread":"control","priority":20}\n',
            ".jsonl")[0], 0)

    def test_default_keeps_unknown_priority_wait_evidence(self):
        with open(os.path.join(ROOT, "examples/traceprinter-sample.txt")) as fh:
            trace = parse_traceprinter(fh.read())
        text = "timestamp_us,event,thread,priority,detail\n" + "".join(
            f"{e.timestamp_us},{e.event},{e.thread},{e.priority},{e.detail}\n"
            for e in trace.events)
        rc, out, _ = self.run_trace(text, strict=False)
        self.assertEqual(rc, 0)
        self.assertIn("long_block", out)
        self.assertEqual(self.run_trace(text)[0], 2)


if __name__ == "__main__":
    unittest.main()
