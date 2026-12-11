# Wave 2 Loop 3 evidence

Run from the repository root:

- `python3 -m evidence.wave2-loop3.check_story`: seven-step timing table, object identity, every ASCII cell vs SVG intervals for ON/OFF at widths 100/20000.
- `python3 -m unittest discover -s tests`: unit.txt, 45 tests (the prior 41 plus four strict-mode tests).
- `sh scripts/verify.sh`: verify.txt, 18 checks.
- `sh scripts/build_linux.sh`: linux.txt, 200 round-trips, zero sequence mismatches. Printed jitter is Linux-only.
- demo-on/off.txt and check-trace-strict-demo/fixture.txt: process output + exit codes 0/1 and 0/2 respectively.
- rendering.txt and surfaces.txt: existing Loop 1/2 probes rerun; 13 refreshed transcripts are in ../transcripts/.

The initial rendering probe incorrectly assumed a 20000 us display axis.
The simulator releases jobs within that horizon, but its last execution
ends at 19400 us. The corrected probe uses timeline.horizon_us(result),
as both renderers do. No product renderer change was needed.

## Numeric audit scope

number-inventory.txt records every digit-bearing line in README,
SUBMISSION, PHASE2 (before this append), and DESIGN. number-audit.txt
contains the measured simulation reports and exit checks. Reviewed groups:

| Claims | Checked against / disposition |
|---|---|
| 41 unit tests in current copy | Now 45, including status, Makefile and CODELAB; historical PHASE2 counts retained |
| 18 verify checks; 200/200, 0 late | Direct runs and fresh transcripts; late means sequence mismatches |
| 4 waits; ON 1050–1650 us; OFF 1650 us | SimResult: ON [1650,1050,1650,1050], OFF four 1650; 0 misses both |
| 2650 us control response; ON jitter 700/700/1950 us, budget 500 | SimResult and analyze_sim default; OFF control jitter 0, telemetry 650, logger 700 |
| 35 jobs; 20 ms horizon; 1 us tick | simulator/demo configuration; plot ends at last run, 19400 us |
| priorities 30/20/15/10; periods 1000/5000/3000/5000; WCET 100/800/600/1900 us | demo_scenario; mutex offsets 100/50 us, holds 600/1800 us; control phase 1000 us |
| 121 CSV events; 61 RUN/56 PREEMPT/4 BLOCK | Regeneration and parser counters; SVG 57 blocks / 4 inversion spans for ON and OFF |
| 7 tour steps; 13 transcripts | Executed tour and capture script; unchanged package size |
| C target three threads vs simulator four | target/rt_watchdog.c and demo_scenario; no equivalence claim |
| priority range 1–255; strict exits 0/2; demo exits 0/1 | Model + strict tests + actual process runs |
| Python 3.10+, zero dependencies; QNX 8.0, x86_64/RPi 5 | Host syntax/dependencies vs intended target identifiers; QNX execution still unverified |
| 5-minute tour, 90-minute codelab; <3-minute video | Reader/recording targets, not measured execution or existing video duration |
| Ports 22/2222, SDP ~6/6.4 GB, QEMU setup commands, dates/deadlines | Existing setup/planning references, not newly measured target evidence; no account/network/SDP action in this loop |
| PHASE2 section numbers, dates, old counts/scores/line references | Historical entries preserved byte-for-byte; latest results supersede old test totals, not historical scoring |

Current README/SUBMISSION/DEMO_SCRIPT/CODELAB contain zero matches for
all requested cliché patterns, bare real-time, and the two prohibited
claims. The only prohibited-phrase matches in README + docs + PHASE2
are PHASE2 §8's two historical quotations of removed wording. The four
SUBMISSION criteria now name RT-Guard's events, windows, strict-mode
exit, or unchanged control response. SVG/report are derived from the
demo and carry 예시; no decorative data was added.

Exactly one new feature: check-trace --strict. Existing converter,
buildfile autostart and status evidence labels were not reimplemented.
Strict priority presence is not proof of provenance, a mutex holder,
or QNX execution. Technological Implementation 4/10 and Innovation 5/10
remain the prior evaluation snapshot; this work does not invent a new score.
