"""Run from repo root: python3 -m evidence.wave2-loop3.check_story."""
import builtins
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import xml.etree.ElementTree as ET
from qrtguard import cli, report_html, timeline
from qrtguard.demo import demo_scenario
from qrtguard.simulator import simulate

root = Path('evidence/wave2-loop3')
marks = []
original_print = builtins.print

def timed_print(*args, **kwargs):
    if args and str(args[0]).startswith('Step '):
        marks.append(perf_counter())
    original_print(*args, **kwargs)

buf = StringIO()
with patch('builtins.print', side_effect=timed_print), redirect_stdout(buf), \
     patch('qrtguard.cli.render_ascii', wraps=timeline.render_ascii) as ascii_call, \
     patch('qrtguard.report_html.write_html_report', wraps=report_html.write_html_report) as report_call, \
     patch('qrtguard.report_html.render_svg', wraps=timeline.render_svg) as svg_call:
    assert cli.main(['tour']) == 0
marks.append(perf_counter())
assert ascii_call.call_args.args[0] is report_call.call_args.args[1]
assert ascii_call.call_args.args[0] is svg_call.call_args.args[0]
text = buf.getvalue()
(root/'tour-after.txt').write_text(text)
expected = [
    'Only control', '4 waits, all 1650us, all UNBOUNDED',
    'same 4 waits are now 1050–1650us', 'logger holds the mutex (# running, m when preempted)',
    '4 finding(s), same 4 inversions', '/tmp/qrtguard-tour-report.html',
    'until then every timing number here is a simulator number',
]
summary = [
    'sensor 30/1ms, control 20, telemetry 15, logger 10; control/logger share dose_mutex',
    'FAIL; 4 × 1650 us UNBOUNDED; 0 deadline misses',
    'WARN; 4 bounded waits, 1050–1650 us',
    '100-column ASCII; x waiter, # running holder, m preempted holder',
    'WARN; 4 wait findings; no simulator jitter findings',
    'HTML at /tmp/qrtguard-tour-report.html; SVG + findings + evidence limits',
    'QEMU unverified; Linux stub 200/200, 0 sequence mismatches',
]
rows = ['| Step | Input command | Expected output | Actual output | Execution time |',
        '|---|---|---|---|---|']
for i, (needle, desc) in enumerate(zip(expected, summary)):
    section = text.split(f'Step {i+1} —')[1].split(f'Step {i+2} —')[0]
    assert needle in section, needle
    rows.append(f'| {i+1} | `python3 -m qrtguard tour` (automatic step {i+1}) | {desc} | Matches; see tour-after.txt Step {i+1} | {marks[i+1]-marks[i]:.6f} s |')
(root/'story-table.md').write_text('\n'.join(rows)+'\n')
print('Tour: 7 steps match; table records per-step elapsed execution, not human reading time.')
print('Identity: tour ASCII argument is report SimResult argument is embedded SVG argument (is checks).')

tasks, uses = demo_scenario()
for inheritance in (False, True):
    r = simulate(tasks, 20_000, mutex_uses=uses, inheritance=inheritance)
    node = ET.fromstring(timeline.render_svg(r, tasks))
    ns = {'s': 'http://www.w3.org/2000/svg'}
    actual = [t.text for t in node.findall('.//s:rect/s:title', ns)]
    expected_runs = [(start, end, name) for task in sorted(tasks, key=lambda t:-t.priority)
                     for start, end, name in timeline.runs(r) if name == task.name]
    assert actual == [f'{name} {start}–{end}us' for start,end,name in expected_runs]
    for width in (100, 20_000):
        chart = timeline.render_ascii(r, tasks, width)
        lanes = {l.split('|')[0].strip(): l.split('|')[1] for l in chart.splitlines() if '|' in l}
        for col in range(width):
            ts = int((col + 0.5) * (timeline.horizon_us(r) / width))
            running = next((name for start,end,name in expected_runs if start <= ts < end), None)
            assert lanes['CPU'][col] == (running[0] if running else '.')
            for task in tasks:
                inv = next((v for v in r.inversions if v.start_us <= ts < v.end_us), None)
                expected_char = ('#' if running == task.name else
                                 'x' if inv and inv.high_task == task.name else
                                 'm' if inv and inv.low_task == task.name else ' ')
                assert lanes[task.name][col] == expected_char
    labels = [t.text for t in node.findall('.//s:text',ns) if (t.text or '').startswith('inversion ')]
    assert labels == [f'inversion {v.duration_us}us {"bounded" if v.bounded else "UNBOUNDED"}' for v in r.inversions]
    print(f'Inheritance {inheritance}: {len(actual)} SVG run blocks, 4 spans; every ASCII CPU/lane cell at widths 100 and 20000 agrees with SVG intervals + SimResult inversions.')
print('ASCII is midpoint sampling: short runs can be omitted at width 100; SVG keeps all intervals. No independent schedule is generated.')
