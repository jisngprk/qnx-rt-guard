"""Replay audit for judge-facing artifacts; run from the repository root."""
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
from qrtguard.cli import main
from qrtguard.demo import demo_scenario, render_trace_csv
from qrtguard.simulator import simulate
from qrtguard.timeline import render_svg, runs

root = Path('evidence/transcripts')
files = sorted(root.glob('*.txt'))
assert len(files) == 13
for p in files:
    text = p.read_text()
    expected = 1 if p.stem == 'demo-off' else 0
    assert text.rstrip().endswith(f'exit: {expected}'), p
    assert not any(x in text for x in ('Traceback (most recent', 'command not found', 'ResourceWarning')), p
    print(f'{p.stem}: exit {expected}; {text.splitlines()[0]}')
assert '18 passed, 0 failed' in (root/'verify.txt').read_text()
assert '200 MsgSend/MsgReceive round-trips, 0 late replies' in (root/'build-linux.txt').read_text()
a = subprocess.check_output(['python3','-m','qrtguard','tour'], text=True)
b = subprocess.check_output(['python3','-m','qrtguard','tour'], text=True)
assert a == b
assert '/tmp/qrtguard-tour-report.html' in a and '/tmp/tmp' not in a
calls = []
def unavailable_tmp(report, result, path):
    calls.append(path)
    if path.startswith('/tmp/'):
        raise OSError('audit: primary path unavailable')
    # Inspect fallback path without writing outside the permitted workspace.
buf=StringIO()
with patch('qrtguard.report_html.write_html_report', side_effect=unavailable_tmp), redirect_stdout(buf):
    assert main(['tour']) == 0
assert calls == ['/tmp/qrtguard-tour-report.html','/var/tmp/qrtguard-tour-report.html']
assert '/var/tmp/qrtguard-tour-report.html' in buf.getvalue()
print('tour: two byte-identical runs; fixed primary path; injected error selects fixed fallback path (no fallback write)')
tasks, uses = demo_scenario()
r = simulate(tasks, 20_000, mutex_uses=uses, inheritance=True)
svg = render_svg(r, tasks)
html = Path('report.html').read_text()
assert svg in html
assert '예시' in svg and '예시' in html
node = ET.fromstring(svg)
ns={'s':'http://www.w3.org/2000/svg'}
actual=[t.text for t in node.findall('.//s:rect/s:title',ns)]
expected=[f'{t.name} {start}–{end}us' for t in sorted(tasks,key=lambda t:-t.priority)
          for start,end,name in runs(r) if name == t.name]
assert actual == expected
labels=[t.text for t in node.findall('.//s:text',ns) if (t.text or '').startswith('inversion ')]
assert labels == [f'inversion {v.duration_us}us bounded' for v in r.inversions]
assert Path('examples/trace-demo.csv').read_text() == render_trace_csv(r,tasks)
assert Path('/tmp/qnx_evidence_report.html').read_bytes() == Path('report.html').read_bytes()
assert Path('/tmp/qrtguard-tour-report.html').read_bytes() == Path('report.html').read_bytes()
print(f'SVG: {len(actual)} run blocks and {len(labels)} inversion labels match actual SimResult; report/tour/captured report byte-identical; CSV regenerated identically')
for name in ['README.md','docs/SUBMISSION.md','docs/DEMO_SCRIPT.md']:
    assert 'QEMU 실증 미완 — host stub + Linux smoke로 의미론 검증, QNX 실증은 myQNX 계정 대기 중.' in Path(name).read_text()
copy=Path('docs/SUBMISSION.md').read_text().split('### Description text — Version B')[1].split('### Version A insert')[0]
assert '[QEMU:' not in copy and '____' not in copy
print('Version B: consistent fallback in three surfaces; paste-ready description has no QEMU placeholder')
