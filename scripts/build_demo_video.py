#!/usr/bin/env python3
"""Render Version B from captured evidence; requires Pillow and ffmpeg."""
from pathlib import Path
import json
import re
import subprocess
import textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'evidence/transcripts'
OUT = ROOT / 'evidence/video'
OUT.mkdir(exist_ok=True)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
BG, FG, MUTED, CYAN, GOLD = '#101720', '#e7edf5', '#9fadc0', '#71d9e8', '#ffd080'

def lines(name):
    raw = (SRC / (name + '.txt')).read_text()
    assert '\nexit: ' in raw, f'Incomplete capture: {name}'
    return raw.splitlines()

def select(name, prefix):
    return [s for s in lines(name) if s.startswith(prefix)]

def one(name, prefix):
    result = select(name, prefix)
    assert len(result) == 1, (name, prefix)
    return result[0]

def command(name):
    return one(name, 'command: ')[len('command: '):]

slides = []
def start(title, label):
    im = Image.new('RGB', (1920, 1080), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1920, 9), fill=CYAN)
    d.text((72, 43), 'QNX RT-GUARD  /  VERSION B  /  HOST-ONLY', font=ImageFont.truetype(FONT, 25), fill=CYAN)
    d.text((72, 105), title, font=ImageFont.truetype(FONT, 43), fill=FG)
    d.text((72, 175), label, font=ImageFont.truetype(FONT, 26), fill=GOLD)
    return im, d

def block(d, text, y, size=30, color=FG, wrap=True):
    f = ImageFont.truetype(FONT, size)
    width = int(1770 / f.getlength('M'))
    for source in text.split('\n'):
        parts = textwrap.wrap(source, width=width, replace_whitespace=False,
                              drop_whitespace=False, break_long_words=False) if wrap else [source]
        for row in parts or ['']:
            assert d.textlength(row, font=f) <= 1776, row
            assert y + size < 985, 'Slide overflow'
            d.text((72, y), row, font=f, fill=color)
            y += size + 9
    return y

def finish(im, source, duration):
    d = ImageDraw.Draw(im)
    d.line((72, 1000, 1848, 1000), fill='#354255', width=2)
    d.text((72, 1020), source, font=ImageFont.truetype(FONT, 21), fill=MUTED)
    n = len(slides) + 1
    d.text((1770, 1020), f'{n:02d}/07', font=ImageFont.truetype(FONT, 21), fill=MUTED)
    name = f'slide-{n:02d}.png'
    im.save(OUT / name)
    slides.append({'file': name, 'duration': duration, 'source': source})

im, d = start('Will your threads meet their deadlines?', 'QNX RT-Guard — infusion-pump simulator example')
block(d, 'QNX RT-Guard — will your threads\nmeet their deadlines?', 300, 49)
tour = lines('tour')
a = tour.index('Step 1 — the question.')
block(d, '\n'.join(tour[a+1:a+5]), 500, 33)
block(d, 'Real host output. Simulated scheduling.\nQEMU execution remains unverified.', 780, 33, CYAN)
finish(im, 'Source: evidence/transcripts/tour.txt • Simulator example', 18)

for name, title, label in [
    ('demo-off', 'Priority inheritance OFF', 'SIMULATOR OUTPUT — unbounded priority inversion'),
    ('demo-on', 'Priority inheritance ON', 'SIMULATOR OUTPUT — bounded waits; WARN remains')]:
    im, d = start(title, label)
    y = block(d, '$ ' + command(name), 270, 32, CYAN)
    y = block(d, one(name, 'Verdict:'), y+35, 36, GOLD)
    y = block(d, one(name, 'Deadline misses:'), y+45, 34)
    y = block(d, '\n'.join(select(name, '  inversion:')), y+35, 31)
    block(d, one(name, 'exit: '), y+38, 28, MUTED)
    finish(im, f'Source: evidence/transcripts/{name}.txt • All timing is simulated', 22)

im, d = start('Timeline: telemetry extends the wait', 'SIMULATOR OUTPUT — x blocked in inversion; m holding mutex')
y = 240
for name in ['timeline-off', 'timeline-on']:
    y = block(d, '$ ' + command(name), y, 26, CYAN)
    body = lines(name)
    a = next(i for i, s in enumerate(body) if s.startswith('== timeline'))
    y = block(d, '\n'.join(body[a:a+7]), y+8, 23, wrap=False)
    # A matching middle wait makes the difference visible without changing any line.
    y = block(d, select(name, 'Inversion:')[1], y+8, 25, GOLD)
    y += 25
finish(im, 'Sources: evidence/transcripts/timeline-off.txt, timeline-on.txt • Verbatim excerpts', 24)

im, d = start('Message passing: Linux host smoke test', 'HOST STUB — rendezvous semantics only')
y = block(d, '$ ' + command('build-linux'), 265, 32, CYAN)
y = block(d, one('build-linux', 'Linux smoke test OK:'), y+35, 37)
y = block(d, one('status', 'Target agent message passing'), y+40, 28)
y = block(d, 'QEMU execution remains unverified — waiting for myQNX account + SDP 8.0', y+55, 38, GOLD)
block(d, '\n'.join(select('status', '* Linux timing') + select('status', '  MsgSend/')), y+40, 28)
finish(im, 'Sources: evidence/transcripts/build-linux.txt, status.txt • No QNX timing claim', 24)

im, d = start('Trace, report, and honest status', 'Simulator-derived CSV; real QNX trace conversion remains unverified')
y = block(d, '$ ' + command('check-trace'), 242, 27, CYAN)
y = block(d, one('check-trace', 'Verdict:'), y+6, 28, GOLD)
y = block(d, one('status', 'Demo trace ->'), y+15, 26)
y = block(d, '$ ' + command('report'), y+18, 26, CYAN)
y = block(d, one('report', 'Wrote '), y+6, 26)
y = block(d, '$ ' + command('status'), y+18, 27, CYAN)
for prefix in ['Host tool (', 'Target agent on QNX', 'Real tracelogger']:
    y = block(d, one('status', prefix), y+10, 25)
block(d, one('verify', 'verify:'), y+18, 25, GOLD)
finish(im, 'Sources: evidence/transcripts/{check-trace,report,status,verify}.txt • Excerpts', 24)

im, d = start('Inspect the evidence. Reproduce the result.', 'HOST-ONLY FALLBACK — QEMU unverified')
block(d, 'https://github.com/jisngprk/qnx-rt-guard', 330, 41, CYAN)
block(d, 'QNX 8.0 · QEMU x86_64 · Python host tool, zero dependencies', 460, 33)
block(d, 'Target platform above; QEMU execution remains unverified.\nWaiting for myQNX account + SDP 8.0.', 590, 30, GOLD)
block(d, 'Inheritance bounds the waits in this model.\nThe remaining verdict is WARN.', 760, 33)
finish(im, 'Version B • Silent slideshow • Repository URL supplied for the closing card', 16)

(OUT / 'manifest.json').write_text(json.dumps(slides, indent=2) + '\n')
concat = ''.join(f"file '{s['file']}'\nduration {s['duration']}\n" for s in slides)
concat += f"file '{slides[-1]['file']}'\n"
(OUT / 'slides.ffconcat').write_text(concat)

# Narration numbers are extracted from the same complete captures as the slides.
off_wait = re.search(r'waited (\d+)us', select('demo-off', '  inversion:')[0]).group(1)
waits = [int(re.search(r'waited (\d+)us', s).group(1)) for s in select('demo-on', '  inversion:')]
count = re.search(r'Inversions: (\d+)', one('demo-on', 'Deadline misses:')).group(1)
misses = re.search(r'Deadline misses: (\d+)', one('demo-on', 'Deadline misses:')).group(1)
smoke = one('build-linux', 'Linux smoke test OK:')
spoken = [
    'In this simulator example, control waits for a mutex held by logger. RT-Guard shows when telemetry extends that wait. Here is an infusion-pump controller: sensor, dose control, telemetry, logger, and one shared mutex.',
    f'Without priority inheritance, the dose thread waits {off_wait} microseconds — unbounded. The simulator verdict is FAIL. There are {count} inversions; both runs still have {misses} deadline misses. These are simulated timings, not measurements from QNX.',
    f'With inheritance, every wait is bounded by the critical section. The {count} waits range from {min(waits)} to {max(waits)} microseconds in this model. The verdict remains WARN. Inheritance bounds the waits; it does not eliminate all scheduling risks.',
    "Look at the timeline, don't take my word for it. Without inheritance, telemetry jumps ahead of the mutex holder while control waits. With inheritance, every wait is bounded by the critical section. One mutex attribute — that's the whole fix in this model. The blocked control row makes the difference visible.",
    f'QEMU execution remains unverified. The host stub and Linux smoke test exercise send/receive/reply rendezvous semantics. The captured result reads: “{smoke}” Here, late means sequence mismatches. QNX verification is waiting for the myQNX account and SDP 8.0.',
    f'The CSV analysis recovers the {count} wait windows. This demo trace is simulator-derived, labelled as such; real QNX trace conversion is still unverified. A trace without priorities reports long waits, not priority inversion. The report retains WARN. This is a recorded status table, not automatic QEMU detection.',
    f'Inheritance bounds the waits in this model. The report shows all {count} windows and the remaining WARN verdict. Code and codelab are linked in the repository. QEMU verification is not yet done.'
]
def stamp(seconds):
    return f'{seconds//60:02d}:{seconds%60:02d}'
md = '# Version B video narration\n\nThis is the silent slideshow Version B, `demo-video.mp4`. Park should voice over this script, or re-record Version A if QEMU lands and actual build, boot, and completed run logs are reviewed. No QEMU execution has been verified.\n\nTiming is exact: 00:00–02:30. The narration follows `docs/DEMO_SCRIPT.md` Version B, with the requested separate inheritance-ON slide. All result numbers below are extracted from the captured transcripts. Displayed terminal excerpts preserve source text with visual line wrapping; headings and caveats are editorial. Linux jitter is excluded.\n'
t = 0
for i, (s, speech) in enumerate(zip(slides, spoken), 1):
    md += f"\n## Slide {i} — {stamp(t)}–{stamp(t+s['duration'])}\n\n{speech}\n\n{s['source']}\n"
    t += s['duration']
md += '\nThe closing URL is user-supplied; publication of the repository has not been checked. The platform tagline describes the intended target, not verified QEMU execution. The Python host tool’s zero-dependency claim does not describe this video builder, which uses Pillow and ffmpeg.\n'
(ROOT / 'docs/VIDEO_NARRATION.md').write_text(md)
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'warning', '-y', '-f', 'concat', '-safe', '0', '-i', str(OUT / 'slides.ffconcat'), '-t', str(t), '-vf', 'fps=1', '-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '2', '-tune', 'stillimage', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', str(ROOT / 'demo-video.mp4')], check=True)
print(f'Created {t}s Version B video with {len(slides)} slides.')
