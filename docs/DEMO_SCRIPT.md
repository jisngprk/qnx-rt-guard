# Demo video script — QNX RT-Guard (< 3 min, YouTube public)

Target length: **2:30–2:45**. No copyrighted music, no third-party
trademarks on screen except QNX / BlackBerry as the platform being
built on. Record in 1080p, terminal font large enough to read at
YouTube 720p. Narration is the script below; on-screen commands are
in `code` blocks.

## Version A — with QEMU footage (preferred; needs Park steps 2–4 done)

| # | Time | On screen | Narration (say this) |
|---|---|---|---|
| 1 | 0:00–0:15 | Title card: "QNX RT-Guard — will your threads meet their deadlines?" + infusion-pump still | "In this simulator example, control waits for a mutex held by logger. RT-Guard shows when telemetry extends that wait." |
| 2 | 0:15–0:45 | Host terminal: `python3 -m qrtguard demo --no-inheritance` — FAIL, 4 unbounded inversions 1650 us | "Here's an infusion-pump controller: sensor, dose control, telemetry, logger, one shared mutex. Without priority inheritance, the dose thread waits 1,650 microseconds — unbounded. The simulator verdict is FAIL; both runs still have zero deadline misses." |
| 3 | 0:45–1:10 | Host terminal: `python3 -m qrtguard timeline --no-inheritance` then `python3 -m qrtguard timeline` — four waits, UNBOUNDED vs bounded (see `evidence/transcripts/timeline-off.txt`, `timeline-on.txt`) | "Look at the timeline, don't take my word for it. Without inheritance, telemetry jumps ahead of the mutex holder while control waits. With inheritance, every wait is bounded by the critical section. One mutex attribute — that's the whole fix." |
| 4 | 1:10–1:40 | Actual QEMU boot and target run logs; show observed counts, not expected counts | "Use the Version A shot-4 transcript template below, filled only from the QEMU logs." |
| 5 | 1:40–2:10 | Host terminal: `python3 -m qrtguard check-trace examples/trace-demo.csv` then `python3 -m qrtguard report --out report.html`; browser shows the HTML report | "The CSV analysis recovers the four wait windows — this demo trace is simulator-derived, labelled as such; real QNX trace conversion is still unverified. A trace without priorities reports long waits, not priority inversion." |
| 6 | 2:10–2:35 | Closing card: repo URL, "QNX 8.0 · QEMU x86_64 · Python host tool, zero dependencies" | "Inheritance bounds the waits in this model. The report shows all four windows and the remaining WARN verdict. Code and codelab are linked below." |

## Version B — host-only fallback (recordable TODAY, no QEMU needed)

QEMU 실증 미완 — host stub + Linux smoke로 의미론 검증, QNX 실증은 myQNX 계정 대기 중.

Use shots 1–3 and 5 above, replace shot 4 below, and close with `python3 -m qrtguard status` and the host-only verification status.

| # | Time | On screen | Narration |
|---|---|---|---|
| 4b | 1:10–1:40 | Split screen: `target/rt_watchdog.c` (message-passing code, `MsgSend`/`MsgReceive` highlighted) + Linux smoke test `sh scripts/build_linux.sh` → "200 MsgSend/MsgReceive round-trips, 0 late". If the viewer is lost, cut to `python3 -m qrtguard tour` Step 4 (the timeline) as the recap visual. | "QEMU execution remains unverified. The host stub and Linux smoke test exercise send/receive/reply rendezvous semantics; QNX verification is waiting for the myQNX account and SDP 8.0." |

**Evidence pack:** every on-screen line in Version B is a verbatim
transcript in `evidence/transcripts/` — see `docs/VIDEO_EVIDENCE.md`
for the shot-by-shot script and the list of things never to show
(no fake QEMU window, no Linux jitter as QNX timing, no invented
QNX numbers). Re-record transcripts with
`sh scripts/capture_evidence.sh` before filming.

**Rule for Version B:** say "QEMU unverified — waiting for myQNX account + SDP 8.0" on screen,
never show a QEMU window that isn't a real QNX boot. If QEMU footage
is ready by 12-14, re-record shot 4 as Version A and re-upload before
submitting; the Devpost video link can be swapped until the deadline.

## Version A shot 4 — transcript template (not captured evidence)

Use only with successful build, boot and completed target run logs reviewed
under PHASE2.md §7.8. Replace each token from that one run; if it failed,
keep Version B. Keep the original log, including stderr and exit status.

On screen: `sh scripts/build_qnx.sh` build log; actual QEMU boot log;
QNX shell `uname -a`, `./rt_watchdog`, then `echo $?`.

[QEMU: SHOT4 — narration fields from PHASE2.md §7.8]
“This is QNX {uname release} in QEMU x86_64, built with SDP {build}.
The separate C target received {received} samples and reported {replied}
replies, with {mismatches} sequence mismatches. These are the observed
message counts. Sensor jitter is not validated. The four-thread timeline
shown earlier is still a simulator example.”

Do not claim the simulated inversion was reproduced on QNX. The C target
has three threads and different work durations. The printed late-replies
counter means sequence mismatches, not missed deadlines.

## Recording checklist (Park)

- [ ] Terminal: font ≥ 18 pt, dark background, no personal paths visible
- [ ] Run each command once before recording so output is clean
- [ ] QEMU shot (A only): boot the image, wait for the shell, run `./rt_watchdog`, keep the whole run on screen
- [ ] Export 1080p, upload to YouTube as **Public** (Devpost requires public), title: "QNX RT-Guard — a scheduling watchdog for QNX 8.0"
- [ ] Paste the YouTube URL into `docs/SUBMISSION.md` and the Devpost form
