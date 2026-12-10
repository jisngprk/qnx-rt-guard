# QNX RT-Guard — a real-time watchdog for QNX 8.0

**Hackathon:** QNX Global Hackathon (BlackBerry / Devpost) — category:
**Developer Tooling & Host Tools**. Also entered for the bonus prizes
**Best Use of QNX-specific Technologies** (native message passing,
priority inheritance, `ClockCycles()`) and **Best Codelab / Tutorial**
(see `docs/CODELAB.md`).

**What it is.** A watchdog that answers one question for QNX developers:
*will this thread set meet its deadlines on QNX 8.0 — and if not, why?*
- **Host tool `qrtguard`** (Python 3.10+, zero dependencies, Linux/macOS/Windows):
  simulates QNX fixed-priority preemptive scheduling with priority
  inheritance, detects deadline misses / jitter / priority inversion,
  analyses `tracelogger` trace exports (CSV/JSONL, plus a `traceprinter`
  converter), validates QNX `.build` files, and writes a self-contained HTML report.
- **Target agent `target/rt_watchdog.c`**: runs on QNX 8.0 (QEMU x86_64
  or Raspberry Pi 5) — a 1 ms sensor thread, a control thread and a
  logger thread communicating via QNX native message passing
  (`name_attach` / `name_open`, `ChannelCreate`, `MsgSend` / `MsgReceive` /
  `MsgReply`), sharing a mutex with `PTHREAD_PRIO_INHERIT`.

## The demo that proves it (numbers, not adjectives)

Infusion-pump scenario — sensor prio 30 / 1 ms, control prio 20,
telemetry prio 15, logger prio 10 sharing `dose_mutex`:

| | Priority inheritance ON | OFF |
|---|---|---|
| Verdict | WARN (bounded waits) | **FAIL — critical real-time violation** |
| Priority inversions | 4, 1050–1650 us, bounded | 4, 1650 us, **unbounded** |
| Deadline misses | 0 | 0 |
| Max response, control | 2650 us | 2650 us |

Reproduce it: `python3 -m qrtguard demo` vs `python3 -m qrtguard demo --no-inheritance`

## Quick start (host tool — no QNX install needed)

```bash
make verify                              # 12 host-side checks, one command
python3 -m unittest discover -s tests    # 31 tests
python3 -m qrtguard demo                     # inheritance ON (WARN, exit 0)
python3 -m qrtguard demo --no-inheritance   # inheritance OFF (FAIL, exit 1)
python3 -m qrtguard loop                     # watchdog loop: detect → prescribe fix → re-verify
python3 -m qrtguard demo --trace-out demo.csv
python3 -m qrtguard check-trace demo.csv     # flags the same 4 inversions
python3 -m qrtguard check-trace examples/trace-demo.csv
python3 -m qrtguard traceprinter-to-csv examples/traceprinter-sample.txt --out tp.csv
python3 -m qrtguard check-buildfile target/qnx-demo.build
python3 -m qrtguard report --out report.html
```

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
| Unit tests | ✅ 31/31 (`make test`) |
| Demo ON / OFF | ✅ WARN / FAIL, numbers above |
| Demo → trace → check-trace | ✅ same 4 inversions flagged |
| traceprinter converter | ✅ fixture converts; `long_block` reported (priority unknown in that format) |
| Buildfile validation | ✅ OK |
| HTML report | ✅ generated (`report.html`) |
| Linux smoke build | ✅ `-Wall -Wextra` clean, 200/200 messages, 0 late |
| Full host verification | ✅ 12/12 (`make verify` / `sh scripts/verify.sh`) |
| qcc compile + QEMU boot/run | ❌ needs Park's myQNX account + SDP 8.0 (`sh scripts/build_qnx.sh` fails closed, exit 2) |
| Real tracelogger trace | ❌ needs QEMU run first |

## Honest status (2026-12-11, phase 2)

- ✅ Host tool: implemented, 31/31 tests pass, demo numbers reproduced,
  demo→trace→analysis loop closed, traceprinter converter added.
- ✅ Target C code: real message passing — control is the server
  (`MsgReceive`/`MsgReply`), sensor the client (`MsgSend`), 200/200
  round-trips with 0 late replies in the Linux smoke test.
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
| `qrtguard/` | host tool: model, simulator, trace parser + traceprinter converter, analysis, buildfile validator, CLI, HTML report |
| `target/rt_watchdog.c` | QNX target agent (message passing, priority inheritance, ClockCycles) |
| `target/qnx-demo.build` | QNX 8.0 boot-image buildfile (QEMU x86_64) |
| `scripts/` | `verify.sh` (12 host checks), `build_linux.sh`, `build_qnx.sh` (fails closed without SDP) |
| `Makefile` | `test demo trace report linux verify qnx` |
| `tests/test_qrtguard.py` | 31 stdlib tests |
| `examples/` | `trace-demo.csv` (simulator trace, 4 inversions), `traceprinter-sample.txt` (converter fixture) |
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
