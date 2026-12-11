# Devpost submission guide — QNX RT-Guard

Official pages: https://qnx.devpost.com/ · rules: https://qnx.devpost.com/rules
**Deadline: 2026-12-15 14:00 EST = 2026-12-16 04:00 KST (Wednesday).**
Category: **Developer Tooling & Host Tools**.
Bonus entries: **Best Use of QNX-specific Technologies** + **Best Codelab / Tutorial**.

> Park only: account creation and the submit click are Park steps —
> the agent must not create accounts or submit. Draft saving is safe
> any time; the draft can be edited until the deadline.

## Step 0 — before touching Devpost (Park, 12-11)

- [ ] Devpost account: https://qnx.devpost.com/ → "Join Hackathon" (free, no payment)
- [ ] myQNX account + free licence: https://www.qnx.com/getqnx → request
      QNX Everywhere (non-commercial) → myQNX License Manager → **accept + deploy**
      (accept alone is not enough)
- [ ] SDP 8.0 install: QNX Software Center (Linux) → install into `~/qnx800`
      (~6.4 GB), then `source ~/qnx800/qnxsdp-env.sh`

## Step 1 — QNX verification (Park, 12-12; send the log to the agent if it fails)

Full step-by-step procedure (stock image first, SSH deploy, what to
send back): **`docs/QEMU.md`**. Short version:

```sh
sh scripts/build_qnx.sh   # qcc compile + mkqnximage; exit 2 with steps if SDP is missing
# First build ~/qnxvm using docs/QEMU.md §2 (the script builds in target/).
cd ~/qnxvm && mkqnximage --run   # wait for "Startup complete"
ssh -p 2222 root@localhost
# on target: scp the qcc-built rt_watchdog over, run it, capture the 4 output lines
```
Optionally capture a real trace for the analyser (the HTML report remains
a simulator example):

```sh
# on target:
tracelogger -f /tmp/trace.kev -s 5
traceprinter -f /tmp/trace.kev > /tmp/trace.txt
# on host:
scp -P 2222 root@localhost:/tmp/trace.txt /tmp/trace.txt
python3 -m qrtguard traceprinter-to-csv /tmp/trace.txt --out examples/trace-real.csv
python3 -m qrtguard check-trace examples/trace-real.csv
```

## Step 2 — GitHub public repo (Park, 12-13)

- [ ] Create a **public** repo on Park's GitHub account (`jisngprk`):
      **`https://github.com/jisngprk/qnx-rt-guard`** (repo name `qnx-rt-guard`;
      local remote is already set to this URL — see `PHASE2.md`
      "공개 repo 준비 상태". Do NOT push until Park provides push auth.)
- [ ] Push the contents of `~/workspace/hackathons/qnx/` (README, LICENSE (MIT),
      `qrtguard/`, `target/`, `tests/`, `examples/`, `docs/`, `scripts/`, `Makefile`)
- [ ] Check the repo's About box shows the MIT licence
- [ ] Repo URL: `https://github.com/jisngprk/qnx-rt-guard`

## Step 3 — demo video (Park, 12-13; script: `docs/DEMO_SCRIPT.md`)

- [ ] Record Version A (with QEMU) if step 1 worked, else Version B (host-only)
- [ ] Upload to YouTube as **Public**, < 3 min, no copyrighted music
- [ ] Video URL goes here: `https://www.youtube.com/watch?v=<id>` ← FILL IN

## Step 4 — Devpost draft (Park, save by 12-14 — do not wait for the last day)

"Enter a Submission" on https://qnx.devpost.com/, fill in:

| Devpost field | Value |
|---|---|
| Project title | **QNX RT-Guard — a scheduling watchdog for QNX 8.0** |
| Tagline (short) | See which thread delays control: compare mutex waits with priority inheritance on and off. |
| Category | Developer Tooling & Host Tools |
| Public code repo URL | the GitHub URL from step 2 |
| Demo video URL | the YouTube URL from step 3 |
| Built with / QNX version | Python host tool + Linux host stub verified; planned QNX SDP 8.0 / QEMU x86_64 target, unverified toolchain `qcc -Vgcc_ntox86_64`; host tool Python 3.10+, zero dependencies |
| Codelab / tutorial URL (bonus field) | `https://github.com/jisngprk/qnx-rt-guard/blob/main/docs/CODELAB.md` |
| Description (long text) | Paste the Version B text below. Only use the separate Version A insert after validating logs against PHASE2.md §7.8. |

### Description text — Version B (paste into Devpost, English)

QEMU 실증 미완 — host stub + Linux smoke로 의미론 검증, QNX 실증은 myQNX 계정 대기 중.

> **QNX RT-Guard** shows which thread delays control in a scheduling
> model. In this demo, priority inheritance bounds four mutex waits;
> it does not eliminate them or establish timing on a QNX target.
>
> **What judges can verify in 5 minutes (no QNX install needed).**
> `python3 -m qrtguard tour` walks through the whole story — the
> failure, the fix, the timeline, the trace, the report — in 7 steps.
> `python3 -m qrtguard timeline` shows the inversion on an ASCII
> schedule. `sh scripts/verify.sh` runs 18 host-side checks, and
> `python3 -m unittest discover -s tests` runs 41 tests. Every number
> below reproduces from those commands.
>
> **Technological Implementation.** The host tool `qrtguard` (Python,
> zero dependencies) simulates QNX fixed-priority preemptive
> scheduling with priority inheritance, analyses `tracelogger` trace
> exports (CSV/JSONL, plus a `traceprinter` converter), validates QNX
> `.build` files, and writes a self-contained HTML report with an SVG
> schedule timeline. Every finding names the thread, the time window,
> the measured number, and a concrete fix. The companion target agent
> (`target/rt_watchdog.c`) is intended for QNX 8.0 and is a separate message-passing workload: sensor (prio 30, 1 ms), control (prio 20) and
> logger (prio 10) communicating over QNX native message passing
> (`name_attach`/`name_open`, `ChannelCreate`, `MsgSend`/`MsgReceive`/
> `MsgReply`), sharing a mutex with `PTHREAD_PRIO_INHERIT`, timestamped
> with `ClockCycles()`. The Linux smoke build uses a host stub
> reproducing single-slot rendezvous semantics (200/200 round-trips,
> 0 reported late replies; that counter detects sequence mismatches).
> This verifies the stub send/receive/reply sequence. The qcc build and
> QNX kernel message passing on QEMU remain unverified.
>
> **Design.** The tour, ASCII timeline and HTML report use the same
> simulation result. The report names the waiting thread and mutex
> for each inversion. For traces without priorities, the analyser
> reports long waits without calling them priority inversions.
>
> **Potential Impact.** A developer can compare mutex protocols before
> building the target. The infusion-pump scenario is an illustrative
> workload, not a medical-device validation: both runs have zero
> deadline misses, but inheritance OFF permits interference from
> telemetry while control waits for the logger.
>
> **Innovation & AI Creativity.** `python3 -m qrtguard loop` applies
> one rule: enable inheritance, then rerun the simulation. It reports
> 4 unbounded waits becoming 4 bounded waits, FAIL becoming WARN.
> This is a deterministic rule, with no AI model in the runtime loop.
>
> **Measured result (infusion-pump demo, simulator numbers).**
> Without priority inheritance the dose-control thread waits 1650 us,
> unbounded — verdict FAIL, critical real-time violation. With
> inheritance the same 4 waits are bounded to 1050–1650 us — verdict
> WARN. The fix is one mutex attribute, and the tool proves it by
> re-running. Reproduce: `python3 -m qrtguard demo` vs
> `python3 -m qrtguard demo --no-inheritance`;
> `python3 -m qrtguard timeline` shows the same windows on a
> schedule; `python3 -m qrtguard check-trace
> examples/trace-demo.csv` flags the same 4 inversions from the trace.
>
> **Honest status.** All timing numbers above are simulator numbers,
> labelled as such. QEMU execution remains unverified. The host stub and Linux smoke test exercise send/receive/reply rendezvous semantics; QNX verification is waiting for the myQNX account and SDP 8.0.
> Run `python3 -m qrtguard status` for the per-check evidence list.
>
> **Try it (no QNX install needed).** `python3 -m unittest discover
> -s tests` (41 tests), `make verify` (18 host-side checks), or follow
> codelab in `docs/CODELAB.md`: reproduce the inversion in the host
> simulator. Its QNX build/run steps remain unverified.

### Version A insert — use only after QEMU logs arrive

Replace the Version B QEMU status sentences in the description, README,
and video with the verified scope below. Keep simulator results separate.

[QEMU: RUN — fill from PHASE2.md §7.8; never paste this template as evidence]
On QNX ____, SDP build ____, QEMU x86_64, the qcc-built target completed
____ received samples and ____ replies; the reported sequence-mismatch
counter was ____. Build/boot/run logs: ____. Sensor jitter: not validated
(the current target mixes ClockCycles ticks with nanoseconds; do not copy
its printed ns value). This run does not validate the four-thread simulator.

## Step 5 — final submit (Park, before 2026-12-16 04:00 KST)

- [ ] All fields filled, video link plays, repo link is public
- [ ] If QEMU numbers arrived after the draft: update the `[QEMU: …]`
      paragraph and re-upload the video (Version A) before submitting
- [ ] Click **Submit**. Screenshot the confirmation page.
- [ ] Judging: Stage One pass/fail, then Stage Two scoring
      2027-01-15 → 2027-01-29; winners ~2027-02-04.

## If QEMU verification fails or runs out of time

Submit anyway by 12-14 with Version B video and the honest fallback
paragraph above. The rules explicitly allow host tools and QEMU is
not the only target; a submitted host tool with verified simulation
beats an unsubmitted QEMU demo. Do **not** claim QNX timing numbers
that were never measured on QNX.
