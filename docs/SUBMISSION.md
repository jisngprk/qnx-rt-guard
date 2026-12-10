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
cd ~/qnxvm && mkqnximage --run   # wait for "Startup complete"
ssh -p 2222 root@localhost
# on target: scp the qcc-built rt_watchdog over, run it, capture the 4 output lines
```
Capture a real trace for the report:

```sh
# on target:
tracelogger -f /tmp/trace.kev -s 5
traceprinter -f /tmp/trace.kev > /tmp/trace.txt
# on host:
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
| Project title | **QNX RT-Guard — a real-time watchdog for QNX 8.0** |
| Tagline (short) | Will your threads meet their deadlines? Simulate it, trace it, fix it — before it fails in the field. |
| Category | Developer Tooling & Host Tools |
| Public code repo URL | the GitHub URL from step 2 |
| Demo video URL | the YouTube URL from step 3 |
| Built with / QNX version | QNX SDP 8.0, target QEMU x86_64 (or Raspberry Pi 5), toolchain `qcc -Vgcc_ntox86_64`; host tool Python 3.10+, zero dependencies |
| Codelab / tutorial URL (bonus field) | `https://github.com/jisngprk/qnx-rt-guard/blob/main/docs/CODELAB.md` |
| Description (long text) | Paste the text below, then replace the `[QEMU: …]` line with the real numbers from step 1 |

### Description text (paste into Devpost, English)

> **QNX RT-Guard** answers one question for QNX developers: will this
> thread set meet its deadlines on QNX 8.0 — and if not, why?
>
> **What it does.** The host tool `qrtguard` (Python, zero dependencies)
> simulates QNX fixed-priority preemptive scheduling with priority
> inheritance, analyses `tracelogger` trace exports (CSV/JSONL, plus a
> `traceprinter` converter), validates QNX `.build` files, and writes a
> self-contained HTML report. Every finding names the thread, the time
> window, the measured number, and a concrete fix. The companion target
> agent (`target/rt_watchdog.c`) runs on QNX 8.0 and is the workload the
> tool reasons about: sensor (prio 30, 1 ms), control (prio 20) and
> logger (prio 10) communicating over QNX native message passing
> (`name_attach`/`name_open`, `ChannelCreate`, `MsgSend`/`MsgReceive`/
> `MsgReply`), sharing a mutex with `PTHREAD_PRIO_INHERIT`, timestamped
> with `ClockCycles()`.
>
> **Measured result (infusion-pump demo).** Without priority
> inheritance the dose-control thread waits 1650 us, unbounded —
> verdict FAIL, critical real-time violation. With inheritance the
> same 4 waits are bounded to 1050–1650 us — verdict WARN. The fix is
> one mutex attribute, and the tool proves it by re-running.
> Reproduce: `python3 -m qrtguard demo` vs `python3 -m qrtguard demo
> --no-inheritance`; `python3 -m qrtguard check-trace
> examples/trace-demo.csv` flags the same 4 inversions from the trace.
>
> **[QEMU: FILL IN from docs/QEMU.md §6 — do not invent numbers]**
> On QNX 8.0 in QEMU (x86_64, SDP Build ____, built with
> `qcc -Vgcc_ntox86_64` and `mkqnximage --type=qemu`), `./rt_watchdog`
> runs 200 sensor samples over native message passing: max sensor
> period jitter ____ ns, ____ late replies, control received/replied
> ____/____ verdicts.
>
> [If QEMU is not verified by submission time, delete the paragraph
> above and use this instead: "QEMU verification is in progress; the
> Linux smoke build exercises the full MsgSend/MsgReceive/MsgReply
> sequence (200/200, 0 late). Simulator numbers are labelled as
> simulator numbers throughout."]
>
> **Try it (no QNX install needed).** `python3 -m unittest discover
> -s tests` (31 tests), `make verify` (12 host-side checks), or follow
> the 90-minute codelab in `docs/CODELAB.md` — reproduce the inversion
> in QEMU, fix it with inheritance, and measure the improvement.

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
