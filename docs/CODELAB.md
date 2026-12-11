# Codelab: Compare priority inheritance in the RT-Guard simulator

*For the QNX Global Hackathon — Best Codelab / Tutorial bonus. Time:
~90 minutes, most of it downloading QNX SDP 8.0. Cost: free (QNX
Everywhere non-commercial licence). You need: a Linux machine
(Ubuntu 22.04/24.04), ~10 GB free disk, no QNX experience, no hardware.*

## What you will do

Reproduce four mutex waits in the host simulator and compare inheritance
ON/OFF (Step 5, no QNX install needed). Both runs have zero deadline
misses; OFF allows telemetry to delay the mutex holder. Steps 1–4 describe
the separate three-thread C target's QNX build/run path, which remains
unverified pending myQNX access. It does not reproduce the four-thread
simulator's inversion. This is an illustrative workload, not device validation.

## Step 1 — Get a free QNX licence (~10 min)

1. Go to **qnx.com/getqnx** and request the free non-commercial
   licence (QNX Everywhere). You need a myQNX account.
2. In myQNX, **accept** the licence and **deploy** it to your account.
   Accepting alone is not the last step — deploy it.

## Step 2 — Install QNX SDP 8.0 (~30 min, mostly download)

1. Download the **QNX Software Center** installer for **Linux Hosts**
   from your myQNX account.
2. Run it as your normal user (no `sudo`), sign in, install
   **QNX SDP 8.0** into `~/qnx800`.
3. Skip the Quick Start QEMU image package (listed at 20 GB) — the
   codelab builds the image locally with `mkqnximage` instead.

```sh
source ~/qnx800/qnxsdp-env.sh
which qcc mkqnximage
```

## Step 3 — Build and boot a QNX image in QEMU (~10 min)

```sh
sudo apt install -y qemu-system-x86 bridge-utils
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519
source ~/qnx800/qnxsdp-env.sh
mkdir -p ~/qnxvm && cd ~/qnxvm
mkqnximage --type=qemu --arch=x86_64 --ssh-ident=$HOME/.ssh/id_ed25519.pub --build
mkqnximage --run   # wait for "Startup complete" in the console
```

Then in another terminal: `ssh -p 2222 root@localhost`. If
`mkqnximage --run` fails on networking, use the user-mode-networking
variant instead — full procedure, the `sshd-auth` gotcha, and what to
send back are in `docs/QEMU.md` (§2–§3, §6). Note: this step builds
the **stock** image first; the custom buildfile
(`target/qnx-demo.build`, auto-start) is a second step whose
`mkqnximage` integration is unverified — see `docs/QEMU.md` §4.

## Step 4 — Run the watchdog agent on target

From the repository root on the host, build and copy to the running stock
image (the custom buildfile's autostart is a separate, unverified path):

```sh
sh scripts/build_qnx.sh
scp -P 2222 /tmp/rt_watchdog root@localhost:/tmp/rt_watchdog
ssh -p 2222 root@localhost 'chmod +x /tmp/rt_watchdog; /tmp/rt_watchdog'
```

Keep the full output and exit status. The printed jitter is not a usable
QNX baseline yet: the current code mixes ClockCycles ticks and ns.
PHASE2.md §7.8 explains which fields can enter the submission.

## Step 5 — Predict the inversion on the host, before you fix it

```sh
python3 -m qrtguard demo --no-inheritance   # FAIL — unbounded inversion
python3 -m qrtguard demo                     # WARN — bounded by inheritance
```

Compare the two verdicts and the inversion durations. The difference
is the simulator inheritance setting. The corresponding C mutex
attribute is `PTHREAD_PRIO_INHERIT`; the C target is a different workload.

## Step 6 — Analyse a real trace

```sh
# on target:
tracelogger -f /tmp/trace.kev -s 5
traceprinter -f /tmp/trace.kev > /tmp/trace.txt
# copy from the target, then convert + analyse on the host:
scp -P 2222 root@localhost:/tmp/trace.txt trace.txt
python3 -m qrtguard traceprinter-to-csv trace.txt --out trace.csv
python3 -m qrtguard check-trace trace.csv
# This report uses the simulator demo, not trace.csv:
python3 -m qrtguard report --out report.html
```

Note: the default `traceprinter` format carries no thread priority,
so a long BLOCK in a real trace is reported as `long_block` evidence,
not as a priority inversion — the inversion verdict needs priorities,
which the simulator trace (`demo --trace-out`) provides.

For a host-only input check, run:

```sh
python3 -m qrtguard check-trace examples/trace-demo.csv --strict  # exit 0
python3 -m qrtguard traceprinter-to-csv examples/traceprinter-sample.txt --out /tmp/rtguard-fixture.csv
python3 -m qrtguard check-trace /tmp/rtguard-fixture.csv --strict  # exit 2, no verdict
```

Strict mode requires priorities 1–255 on every scheduling event in CSV
or JSONL; INTR/TIMER are exempt. Supply a verified thread table before
using it on target exports. It cannot verify the supplied values' origin.
Default mode still reports unknown-priority waits as `long_block`.

## What you learned

- How to get free QNX 8.0, build and boot a QNX image in QEMU.
- QNX fixed-priority preemptive scheduling, and why a low-priority
  mutex holder can delay a high-priority thread (priority inversion).
- How priority inheritance bounds that wait to the critical section.
- How to capture a kernel trace with `tracelogger` and read it with
  a host tool instead of eyeballing `traceprinter` output.

## Status note

Steps 1–4 and 6 (real-trace conversion) are documented from the
official QNX guides and community codelabs, but have **not yet been
replayed end-to-end in this workspace** — they need the myQNX account
and SDP download. The converter itself (`traceprinter-to-csv`) is
implemented and tested against a fixture grounded in the official
`traceprinter` docs (`examples/traceprinter-sample.txt`); it still
needs a real QEMU trace to confirm the SDP build's exact output.
Steps 5 (host tool) is verified: 45/45 tests pass,
demo numbers reproduced 2026-12-11. If a step fails for you, the host
tool still runs without any QNX install (`python3 -m qrtguard demo`).
