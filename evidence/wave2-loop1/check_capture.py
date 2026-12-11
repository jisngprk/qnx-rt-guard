"""Exercise the actual capture() body in an isolated evidence directory."""
from pathlib import Path
import subprocess

source = Path('scripts/capture_evidence.sh').read_text()
function = source[source.index('capture() {'):source.index('\ncapture tour')]
assert '"$@"\n        rc=$?\n' in function
out = Path('evidence/wave2-loop1/capture-probe')
out.mkdir(exist_ok=True)
script = f'OUT={out}\nCOMMIT=$(git rev-parse --short HEAD)\nDATE=$(date -u)\n' + function + '''
capture demo-on python3 -m qrtguard demo
capture demo-off python3 -m qrtguard demo --no-inheritance
capture exit-seven sh -c 'exit 7'
'''
r = subprocess.run(['sh'], input=script, text=True, capture_output=True)
assert r.returncode == 0, r.stderr
for name, expected in [('demo-on', 0), ('demo-off', 1), ('exit-seven', 7)]:
    footer = (out / (name + '.txt')).read_text().splitlines()[-1]
    assert footer == f'exit: {expected}', footer
    print(f'{name}: {footer} (capture() extracted unchanged from scripts/capture_evidence.sh)')
print('reproduction: no regression ($? saved immediately; arbitrary nonzero exit preserved)')
