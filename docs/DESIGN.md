# QNX RT-Guard — design notes (phase 2)

## Problem

A control thread can wait for a logger even when its own priority is
higher. RT-Guard makes those mutex waits visible in a scheduling model. RT-Guard is a
watchdog that turns those streams — or a design-time model of the
same thread set — into a verdict (PASS / WARN / FAIL) with a number,
a time window, and a concrete fix for every finding.

## Architecture

```
                    +------------------+
                    |  QNX 8.0 target  |  (QEMU x86_64, or RPi 5)
                    |  rt_watchdog.c   |  sensor 30 / control 20 /
                    |  MsgSend/Receive |  logger 10, dose_mutex
                    |  + tracelogger   |  PTHREAD_PRIO_INHERIT
                    +--------+---------+
                             | trace.kev -> traceprinter -> CSV
                             v
  +------------------+   +------------------+   +------------------+
  | model.py         |   | simulator.py     |   | analyze.py       |
  | Task/Job/Mutex   |-->| fixed-priority   |-->| findings with    |
  | QNX prio 1..255  |   | preemptive, 1us  |   | severity, window,|
  | FIFO/RR, phase   |   | tick, inheritance|   | measured number, |
  +------------------+   +------------------+   | remediation      |
                             ^                   +------------------+
  +------------------+       |                   +------------------+
  | trace.py         |-------+                   | report_html.py   |
  | CSV/JSONL parse  |   +------------------+    | self-contained   |
  | traceprinter ->  |   | buildfile.py     |    | HTML report      |
  | CSV converter    |   | .build validator |    +------------------+
  +------------------+   +------------------+   | cli.py / demo.py |
                                                | demo scenario +  |
                                                | trace generator  |
                                                +------------------+
```

The **host tool** (`qrtguard`, Python 3.10+,
zero dependencies) is the submission's core: it simulates QNX
fixed-priority preemptive scheduling with priority inheritance,
analyses trace exports, validates `.build` files, and writes an HTML
report. The **target agent** (`target/rt_watchdog.c`) is a separate three-thread
message-passing workload. Its work durations differ from the four-thread
simulator; QNX execution remains unverified.

## Why a simulator, not just a trace reader

A trace reader can only judge a system that already runs. A
developer choosing priorities for a *new* thread set needs the
answer before the hardware exists. The simulator is that
design-time check: deterministic (same task set → same verdict,
tested), single-core, 1 us tick, with the exact QNX semantics that
matter here — highest effective priority runs, inheritance boosts a
mutex holder to its highest-priority waiter, inversion is measured
as the high-priority waiter's blocked time. Its limits are stated
in the README, not hidden: one core, one mutex per job in the demo,
no interrupt modelling. It is a watchdog, not a schedulability proof.

## The demo scenario (infusion pump)

Four threads, one shared mutex — the textbook priority inversion,
with the medium-priority thread that makes it unbounded:

| Thread | Prio | Period | WCET | Holds `dose_mutex` |
|---|---|---|---|---|
| sensor (critical) | 30 | 1000 us | 100 us | — |
| control | 20 | 5000 us | 800 us | 600 us @ +100 us |
| telemetry | 15 | 3000 us | 600 us | — |
| logger | 10 | 5000 us | 1900 us | 1800 us @ +50 us |

Measured (simulator, horizon 20 ms, 35 jobs, 0 deadline misses):

| | Inheritance ON | OFF |
|---|---|---|
| Verdict | WARN | **FAIL (unbounded mutex waits)** |
| Inversions | 4, 1050–1650 us, **bounded** | 4, 1650 us, **unbounded** |
| Max response, control | 2650 us | 2650 us |

The fix the tool prescribes is exactly one mutex attribute
(`PTHREAD_PRIO_INHERIT`) — and the demo proves the prescription
works by re-running with it on.

## QNX-specific technology used (bonus: Best Use of QNX-specific Technologies)

- **Native message passing**: control is the server
  (`ChannelCreate` + `name_attach("rt_watchdog")`,
  `MsgReceive`/`MsgReply` per sample); sensor is the client
  (`name_open` with retry, `MsgSend` per sample, out-of-order
  detection on replies). Linux smoke-test stubs implement a real
  rendezvous so the sequence is exercised on the host
  (200/200 round-trips, 0 late).
- **`ClockCycles()`** cycle-counter timestamps on target (not nanoseconds); `CLOCK_MONOTONIC`
  only in the Linux stubs.
- **Priority inheritance mutex** (`PTHREAD_PRIO_INHERIT`) — the
  mechanism the whole demo turns on.
- **QNX priorities 1–255, SCHED_FIFO**, validated by the model
  (out-of-range priority is a `ValueError`, tested).
- **`.build` file + `mkqnximage --type=qemu --arch=x86_64`** for the
  boot image; `tracelogger`/`traceprinter` for the trace path, with a
  converter grounded in the QNX 8.0 `traceprinter` docs.

## Judging criteria → evidence (official rules §6, equal weight)

| Criterion | Evidence in this repo |
|---|---|
| Technological Implementation | Host tool + Linux host-stub target build run (QNX execution unverified); 45 tests; `make verify` (18 checks); deterministic simulator; host-stub send/receive/reply rendezvous; `qrtguard status` names the evidence for every claim |
| Design | One question, one verdict, one fix per finding; HTML report a non-expert can read; `qrtguard tour` walks a judge through the whole story in 5 minutes; `timeline` shows the inversion on a schedule; codelab teaches the concept in 90 min |
| Potential Impact | Illustrative infusion-pump scenario: both simulator runs have zero deadline misses; the tool identifies four mutex waits; video evidence pack (`docs/VIDEO_EVIDENCE.md`) shows the failure and the fix without faking a QEMU run |
| Innovation & AI Creativity | Watchdog as an autonomous loop (monitor → detect → diagnose → prescribe → re-verify by simulation) — `qrtguard loop` runs it in code; trace analysis that refuses to over-claim (see below); timeline visualisation makes an invisible scheduling failure visible |

## Honesty rules built into the tool

1. **A trace without priorities is evidence, not a verdict.**
   `traceprinter`'s default format carries no thread priority, so
   `analyze_trace` reports long BLOCK waits from such traces as
   `long_block` findings — never as `priority_inversion`. The demo
   CSV (simulator-derived, real priorities) is the path that yields
   an inversion verdict. `check-trace --strict` rejects missing or invalid
   scheduling priorities with exit 2 before analysis; it also rejects an
   input with no scheduling events. Priority presence is not provenance.
2. **Linux numbers are Linux numbers.** The smoke-test build prints
   Linux jitter (tens of ms on a shared non-RT VM) and the README
   forbids quoting it as QNX timing. No QNX timing number in this
   repo is claimed from a real QNX run until `scripts/build_qnx.sh`
   succeeds on Park's SDP install.
3. **The QNX build fails closed.** `scripts/build_qnx.sh` exits 2
   with Park's exact steps when `qcc` is absent; it never prints a
   fake success.

## Verification matrix (2026-12-11, phase 2)

| Check | Result | How |
|---|---|---|
| Unit tests | ✅ 45/45 | `python3 -m unittest discover -s tests` |
| Demo ON / OFF | ✅ WARN / FAIL, numbers as §demo | `python3 -m qrtguard demo [--no-inheritance]` |
| Demo → trace → check-trace | ✅ 4 inversions flagged | `demo --trace-out` + `check-trace` |
| Trace example | ✅ WARN, 4 inversions | `check-trace examples/trace-demo.csv` |
| traceprinter converter | ✅ fixture converts, `long_block` | `traceprinter-to-csv examples/traceprinter-sample.txt` |
| Buildfile validation | ✅ OK | `check-buildfile target/qnx-demo.build` |
| HTML report | ✅ generated, SVG timeline embedded | `report --out report.html` |
| Timeline (ASCII + SVG) | ✅ inversion windows visible, same data as verdict | `timeline [--no-inheritance] [--out timeline.svg]` |
| Guided tour | ✅ 7 steps, exit 0 | `qrtguard tour` |
| Honest status | ✅ verified vs not-yet-verified, evidence per row | `qrtguard status` |
| Video evidence pack | ✅ 13 verbatim transcripts | `sh scripts/capture_evidence.sh` |
| Linux smoke build | ✅ 200/200 msgs, 0 late, `-Wall -Wextra` clean | `sh scripts/build_linux.sh` |
| Full host verification | ✅ 18/18 | `sh scripts/verify.sh` |
| qcc compile | ❌ needs Park (myQNX + SDP) | `sh scripts/build_qnx.sh` → exit 2 |
| QEMU boot + run | ❌ needs Park (SDP + QEMU) | after qcc passes |
| Real tracelogger trace | ❌ needs QEMU run first | `tracelogger` on target, then converter |

## Files

| Path | What |
|---|---|
| `qrtguard/model.py` | Task/Job/Mutex + QNX scheduling semantics |
| `qrtguard/simulator.py` | deterministic fixed-priority simulator |
| `qrtguard/analyze.py` | findings, verdicts, remediations |
| `qrtguard/trace.py` | CSV/JSONL parser + traceprinter converter |
| `qrtguard/buildfile.py` | `.build` validator |
| `qrtguard/demo.py` | infusion-pump scenario + trace generator |
| `qrtguard/report_html.py` | HTML report writer |
| `qrtguard/cli.py` | `demo`, `check-trace`, `traceprinter-to-csv`, `check-buildfile`, `report` |
| `target/rt_watchdog.c` | QNX target agent (message passing, inheritance) |
| `target/qnx_stubs.h` | Linux stubs incl. MsgSend/Receive/Reply rendezvous |
| `target/qnx-demo.build` | QEMU x86_64 boot image description |
| `scripts/verify.sh` | 18 host-side checks, one command |
| `scripts/build_linux.sh` | Linux smoke build + run |
| `scripts/build_qnx.sh` | qcc + mkqnximage, fails closed without SDP |
| `docs/CODELAB.md` | 90-min codelab (Best Codelab bonus) |
| `docs/TRACE_FORMAT.md` | trace formats + converter mapping |
| `docs/DEMO_SCRIPT.md` | <3 min demo video script |
| `docs/SUBMISSION.md` | Devpost submission guide |
