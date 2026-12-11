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
> `python3 -m unittest discover -s tests` runs 45 tests. Every number
> below reproduces from those commands.
>
> **Technological Implementation.** RT-Guard's demo CSV contains 121
> events, including 56 PREEMPT and four BLOCK events. `check-trace
> examples/trace-demo.csv --strict` accepts their configured priorities;
> the converted traceprinter fixture exits 2 because its priorities are
> unknown. That gives CI a checkable input requirement before a wait is
> interpreted. The separate C target uses MsgSend/MsgReceive/MsgReply;
> the Linux host stub completes 200/200 round-trips with zero sequence
> mismatches. qcc compilation and QEMU execution remain unverified.
>
> **Design.** Tour Step 4 and Step 6 pass the same simulation result to
> the ASCII renderer and HTML report. The SVG retains all 57 run blocks;
> the default terminal view samples 100 columns. Both list the four
> control/logger wait windows on dose_mutex. The CSV view recovers those
> waits but does not reproduce the simulator's jitter findings.
>
> **Potential Impact.** In our infusion-pump example, control's maximum
> response stays 2650 us with inheritance both OFF and ON. We keep that
> unchanged number visible: the benefit is removing telemetry's
> interference during mutex waits, not eliminating waits or proving
> device safety. A developer can inspect those windows before changing
> the mutex protocol in a target workload.
>
> **Innovation & AI Creativity.** `python3 -m qrtguard loop` enables
> inheritance and reruns this scenario: four unbounded waits become
> four bounded waits, FAIL becomes WARN. We also reject missing-priority
> input on request with `check-trace --strict`, instead of letting CI
> mistake an incomplete trace for an inversion check. Neither operation
> uses an AI model; both can be replayed on the host without QNX.
>
> **Measured result (infusion-pump demo, simulator numbers).**
> Without priority inheritance the dose-control thread waits 1650 us,
> unbounded — verdict FAIL. With
> inheritance the same 4 waits are bounded to 1050–1650 us — verdict
> WARN. Response-time jitter remains 700 us for control/logger and
> 1950 us for telemetry against a 500 us budget. The model checks the
> mutex attribute change by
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
> -s tests` (45 tests), `make verify` (18 host-side checks), or follow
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
