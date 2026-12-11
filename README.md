# QNX RT-Guard — a scheduling watchdog for QNX 8.0

**Hackathon:** QNX Global Hackathon (BlackBerry / Devpost) — category:
**Developer Tooling & Host Tools**. Also entered for the bonus prizes
**Best Use of QNX-specific Technologies** (native message passing,
priority inheritance, `ClockCycles()`) and **Best Codelab / Tutorial**
(see `docs/CODELAB.md`).

**What it is.** A host tool that identifies which thread delays control
in a fixed-priority scheduling model. It reports waits and deadline misses;
it does not predict measured QNX timing.

QEMU 실증 미완 — host stub + Linux smoke로 의미론 검증, QNX 실증은 myQNX 계정 대기 중.

QEMU execution remains unverified. The host stub and Linux smoke test exercise send/receive/reply rendezvous semantics; QNX verification is waiting for the myQNX account and SDP 8.0.
- **Host tool `qrtguard`** (Python 3.10+, zero dependencies, Linux/macOS/Windows):
  simulates QNX fixed-priority preemptive scheduling with priority
  inheritance, detects deadline misses / jitter / priority inversion,
  analyses `tracelogger` trace exports (CSV/JSONL, plus a `traceprinter`
  converter), validates QNX `.build` files, and writes a self-contained HTML report.
- **Target agent `target/rt_watchdog.c`**: intended for QNX 8.0 (QEMU x86_64
  or Raspberry Pi 5; qcc build and target execution remain unverified) — a 1 ms sensor thread, a control thread and a
  logger thread communicating via QNX native message passing
  (`name_attach` / `name_open`, `ChannelCreate`, `MsgSend` / `MsgReceive` /
  `MsgReply`), sharing a mutex with `PTHREAD_PRIO_INHERIT`. The Linux
  build uses `target/qnx_stubs.h`, a host stub reproducing single-slot
  rendezvous semantics; it does not verify QNX kernel message passing.

## Simulator example (예시): priority inheritance ON / OFF

Infusion-pump scenario — sensor prio 30 / 1 ms, control prio 20,
telemetry prio 15, logger prio 10 sharing `dose_mutex`:

| | Priority inheritance ON | OFF |
|---|---|---|
| Verdict | WARN (bounded waits) | **FAIL (unbounded mutex waits)** |
| Priority inversions | 4, 1050–1650 us, bounded | 4, 1650 us, **unbounded** |
| Deadline misses | 0 | 0 |
| Max response, control | 2650 us | 2650 us |

The verdict wording is a simulator classification. Both runs have zero
deadline misses; response-time jitter still exceeds the 500 us budget
(ON: control/logger 700 us, telemetry 1950 us).

Reproduce it: `python3 -m qrtguard demo` vs `python3 -m qrtguard demo --no-inheritance`

## Judge walkthrough (5 minutes, no QNX install needed)

```bash
python3 -m qrtguard tour      # guided tour: the question, the failure, the fix, the timeline
python3 -m qrtguard timeline  # ASCII schedule — see the inversion, don't just read the number
python3 -m qrtguard status    # honest status: what is verified, what is not, and by what
sh scripts/verify.sh          # 18 host-side checks, one command
```

The tour runs the failure first (inheritance OFF: FAIL, 4 unbounded
waits), then the fix (ON: WARN, same 4 waits bounded), then the same
four wait windows from simulator-derived CSV, then an HTML report. Nothing in it
needs QEMU; the parts that do are labelled, not hidden — see
`qrtguard status`.

## Quick start (host tool — no QNX install needed)

```bash
make verify                              # 18 host-side checks, one command
python3 -m unittest discover -s tests    # 45 tests
python3 -m qrtguard tour                     # guided 5-minute walkthrough
python3 -m qrtguard timeline                 # ASCII schedule timeline (SVG with --out)
python3 -m qrtguard status                   # honest status, with evidence per row
python3 -m qrtguard demo                     # inheritance ON (WARN, exit 0)
python3 -m qrtguard demo --no-inheritance   # inheritance OFF (FAIL, exit 1)
python3 -m qrtguard loop                     # watchdog loop: detect → prescribe fix → re-verify
python3 -m qrtguard demo --trace-out demo.csv
python3 -m qrtguard check-trace demo.csv     # flags the same 4 inversions
python3 -m qrtguard check-trace examples/trace-demo.csv --strict
python3 -m qrtguard traceprinter-to-csv examples/traceprinter-sample.txt --out tp.csv
python3 -m qrtguard check-buildfile target/qnx-demo.build
python3 -m qrtguard report --out report.html
```

`check-trace --strict` exits 2 without a verdict if any scheduling event
has a missing, zero, or out-of-range priority (valid range: 1–255), or
there are no scheduling events. CSV and JSONL are supported; INTR/TIMER
need no thread priority. Use this as a CI input gate before interpreting
waits. It checks supplied priorities, not their provenance. The default
mode still reports `long_block` for the traceprinter fixture with unknown
priorities. Strict mode does not prove a mutex holder or QNX execution.

## QNX target build (needs QNX SDP 8.0 — see RESEARCH.md)

```bash
# 1. Park: myQNX account at qnx.com/getqnx, accept + deploy the free
#    QNX Everywhere (non-commercial) licence, install QNX SDP 8.0.
sh scripts/build_qnx.sh   # qcc + mkqnximage; exits 2 with Park steps if SDP is absent
# Full QEMU boot/run procedure (stock image + SSH deploy): docs/QEMU.md
# equivalent manual steps:
source ~/qnx800/qnxsdp-env.sh
qcc -Vgcc_ntox86_64 -o rt_watchdog target/rt_watchdog.c -lsocket
# mkqnximage image build — NOTE: whether it consumes target/qnx-demo.build
# (custom buildfile) is unverified; see docs/QEMU.md §4. Stock image first:
mkdir -p ~/qnxvm && cd ~/qnxvm
mkqnximage --type=qemu --arch=x86_64 --ssh-ident=$HOME/.ssh/id_ed25519.pub --build
mkqnximage --run   # wait for "Startup complete", then ssh -p 2222 root@localhost
```

Linux smoke test (logic + message-passing sequence only — timing from
this build is Linux timing, never QNX timing):

```bash
sh scripts/build_linux.sh
# gcc -Wall -Wextra -I target -o /tmp/rt_watchdog_linux target/rt_watchdog.c -lpthread
# /tmp/rt_watchdog_linux   -> 200 MsgSend/MsgReceive round-trips, 0 late replies
```

## Verification matrix (2026-12-11, phase 2)

| Check | Result |
|---|---|
| Unit tests | ✅ 45/45 (`make test`) |
| Demo ON / OFF | ✅ WARN / FAIL, numbers above |
| Demo → trace → check-trace | ✅ same 4 inversions flagged |
| traceprinter converter | ✅ fixture converts; `long_block` reported (priority unknown in that format) |
| Buildfile validation | ✅ OK |
| HTML report | ✅ generated (`report.html`), SVG timeline embedded |
| Timeline (ASCII + SVG) | ✅ inversion windows visible, derived from the same data as the verdict |
| Guided tour / honest status | ✅ `qrtguard tour` + `qrtguard status` run, exit 0 |
| Linux smoke build | ✅ `-Wall -Wextra` clean, 200/200 messages, 0 late |
| Full host verification | ✅ 18/18 (`make verify` / `sh scripts/verify.sh`) |
| Video evidence (no QEMU) | ✅ 13 verbatim transcripts (`evidence/transcripts/`, `docs/VIDEO_EVIDENCE.md`) |
| qcc compile + QEMU boot/run | ❌ needs Park's myQNX account + SDP 8.0 (`sh scripts/build_qnx.sh` fails closed, exit 2) |
| Real tracelogger trace | ❌ needs QEMU run first |

## Honest status (2026-12-11, phase 2)

- ✅ Host tool: implemented, 45/45 tests pass, demo numbers reproduced,
  demo→trace→analysis loop closed, traceprinter converter added.
  Judge walkthrough (`tour`, `timeline`, `status`), SVG timeline in the
  HTML report, and a 13-transcript video evidence pack added in Loop 2.
- ✅ Target C code: host-stub rendezvous verified — control is the server
  (`MsgReceive`/`MsgReply`), sensor the client (`MsgSend`), 200/200
  round-trips with 0 late replies in the Linux smoke test. This exercises
  the stub send/receive/reply sequence, not QNX execution. The printed
  "late replies" counter detects sequence mismatches, not deadline misses.
- ✅ Design doc (`docs/DESIGN.md`), demo video script (`docs/DEMO_SCRIPT.md`,
  host-only fallback included), Devpost submission guide (`docs/SUBMISSION.md`).
- ❌ **Not yet verified:** `qcc` compile and QEMU boot/run. They need a
  myQNX account + SDP 8.0 download (~6 GB), which only Park can
  provision — see `RESEARCH.md` "Park 직접 단계" and `docs/SUBMISSION.md`.
  No QNX timing number in this repo is claimed from a real QNX run;
  simulator numbers are labelled as simulator numbers.
- Simulator limits: single core, 1 us tick, one mutex per job in the
  demo, no multicore / interrupt modelling. It is a design-time
  watchdog, not a schedulability proof. A traceprinter export carries
  no thread priority, so long waits from it are reported as `long_block`
  evidence, never as a priority inversion.

## Layout

| Path | What |
|---|---|
| `qrtguard/` | host tool: model, simulator, trace parser + traceprinter converter, analysis, buildfile validator, CLI, HTML report, timeline visualisation (`timeline.py`), guided tour + honest status |
| `target/rt_watchdog.c` | QNX target agent (message passing, priority inheritance, ClockCycles) |
| `target/qnx-demo.build` | QNX 8.0 boot-image buildfile (QEMU x86_64) |
| `scripts/` | `verify.sh` (18 host checks), `build_linux.sh`, `build_qnx.sh` (fails closed without SDP), `capture_evidence.sh` (13 verbatim transcripts) |
| `Makefile` | `test demo timeline tour status trace report linux verify qnx` |
| `tests/test_qrtguard.py` | 45 stdlib tests |
| `examples/` | `trace-demo.csv` (simulator trace, 4 inversions), `traceprinter-sample.txt` (converter fixture) |
| `evidence/transcripts/` | verbatim transcripts of every host command (video evidence pack) |
| `docs/VIDEO_EVIDENCE.md` | shot-by-shot video script for the no-QEMU Version B + never-show list |
| `docs/QEMU.md` | QEMU boot/run procedure + what to send back (Park step, not yet replayed) |
| `docs/DESIGN.md` | architecture + judging-criteria mapping + verification matrix |
| `docs/CODELAB.md` | codelab for the Best Codelab/Tutorial bonus |
| `docs/TRACE_FORMAT.md` | trace CSV/JSONL format + traceprinter converter mapping |
| `docs/DEMO_SCRIPT.md` | <3 min demo video script (QEMU + host-only fallback) |
| `docs/SUBMISSION.md` | Devpost submission guide (fields, draft by 12-14) |
| `RESEARCH.md` | hackathon rules, eligibility, Park's steps, phase-1 progress |
| `PHASE2.md` | phase-2 progress log |

## License

MIT — see `LICENSE`. QNX is a trademark of BlackBerry Ltd; this is an
independent hackathon entry, not affiliated with or endorsed by BlackBerry.
