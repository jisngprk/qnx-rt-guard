# Demo video script — QNX RT-Guard (< 3 min, YouTube public)

Target length: **2:30–2:45**. No copyrighted music, no third-party
trademarks on screen except QNX / BlackBerry as the platform being
built on. Record in 1080p, terminal font large enough to read at
YouTube 720p. Narration is the script below; on-screen commands are
in `code` blocks.

## Version A — with QEMU footage (preferred; needs Park steps 2–4 done)

| # | Time | On screen | Narration (say this) |
|---|---|---|---|
| 1 | 0:00–0:15 | Title card: "QNX RT-Guard — will your threads meet their deadlines?" + infusion-pump still | "QNX is a real-time OS — but until it fails in the field, you can't see whether your threads will meet their deadlines. RT-Guard is a watchdog that answers that question before you ship." |
| 2 | 0:15–0:45 | Host terminal: `python3 -m qrtguard demo --no-inheritance` — FAIL, 4 unbounded inversions 1650 us | "Here's an infusion-pump controller: sensor, dose control, telemetry, logger, one shared mutex. Without priority inheritance, the dose thread waits 1,650 microseconds — unbounded. The verdict: fail, critical real-time violation." |
| 3 | 0:45–1:10 | Host terminal: `python3 -m qrtguard demo` — WARN, 4 bounded inversions 1050–1650 us | "One mutex attribute — priority inheritance — bounds every wait to the critical section. Same threads, same load: the wait is now bounded. The tool doesn't just flag the problem, it prescribes the fix." |
| 4 | 1:10–1:40 | QEMU window: QNX 8.0 boots, `./rt_watchdog` runs; terminal shows "200 samples sent via MsgSend… late replies 0" | "And this isn't only a simulation. The same thread set runs on QNX 8.0 in QEMU — sensor and control talking over native QNX message passing, sharing the mutex with priority inheritance." |
| 5 | 1:40–2:10 | Host terminal: `python3 -m qrtguard check-trace examples/trace-demo.csv` then `report --out report.html`; browser shows the HTML report | "A real kernel trace goes through the same analysis — a traceprinter export converts to CSV, the watchdog flags the same inversion, and writes a report a teammate can read without knowing QNX internals." |
| 6 | 2:10–2:35 | Closing card: repo URL, "QNX 8.0 · QEMU x86_64 · Python host tool, zero dependencies" | "RT-Guard: simulate it, trace it, fix it — before the deadline finds your patient. Code and codelab are in the repo linked below." |

## Version B — host-only fallback (recordable TODAY, no QEMU needed)

Same as Version A, but shot 4 is replaced:

| # | Time | On screen | Narration |
|---|---|---|---|
| 4b | 1:10–1:40 | Split screen: `target/rt_watchdog.c` (message-passing code, `MsgSend`/`MsgReceive` highlighted) + Linux smoke test `sh scripts/build_linux.sh` → "200 MsgSend/MsgReceive round-trips, 0 late" | "The target agent is written against the QNX 8.0 headers — native message passing, ClockCycles timestamps, inheritance mutex. The Linux smoke build already exercises the full send-receive-reply sequence; the QEMU run is the same binary under qcc." |

**Rule for Version B:** say "QEMU verification in progress" on screen,
never show a QEMU window that isn't a real QNX boot. If QEMU footage
is ready by 12-14, re-record shot 4 as Version A and re-upload before
submitting; the Devpost video link can be swapped until the deadline.

## Recording checklist (Park)

- [ ] Terminal: font ≥ 18 pt, dark background, no personal paths visible
- [ ] Run each command once before recording so output is clean
- [ ] QEMU shot (A only): boot the image, wait for the shell, run `./rt_watchdog`, keep the whole run on screen
- [ ] Export 1080p, upload to YouTube as **Public** (Devpost requires public), title: "QNX RT-Guard — a real-time watchdog for QNX 8.0"
- [ ] Paste the YouTube URL into `docs/SUBMISSION.md` and the Devpost form
