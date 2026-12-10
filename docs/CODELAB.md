# Codelab: Find a priority inversion on QNX 8.0 before it finds your patient

*For the QNX Global Hackathon — Best Codelab / Tutorial bonus. Time:
~90 minutes, most of it downloading QNX SDP 8.0. Cost: free (QNX
Everywhere non-commercial licence). You need: a Linux machine
(Ubuntu 22.04/24.04), ~10 GB free disk, no QNX experience, no hardware.*

## What you will do

Boot QNX 8.0 in QEMU, run a small infusion-pump workload that
deliberately causes a priority inversion, measure exactly how late the
urgent thread was — then fix the inversion with priority inheritance
and measure the improvement. You will use **QNX RT-Guard**
(`qrtguard`), the host tool in this repo.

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

```sh
qcc -Vgcc_ntox86_64 -o rt_watchdog rt_watchdog.c -lsocket
# the buildfile already copies rt_watchdog into the image and starts
# it at boot (see the .script section of qnx-demo.build); the shell
# stays open for inspection. To run it again by hand: ./rt_watchdog
```

Watch the sensor thread's max jitter. That number is your baseline.

## Step 5 — Predict the inversion on the host, before you fix it

```sh
python3 -m qrtguard demo --no-inheritance   # FAIL — unbounded inversion
python3 -m qrtguard demo                     # WARN — bounded by inheritance
```

Compare the two verdicts and the inversion durations. The difference
is exactly one mutex attribute: `PTHREAD_PRIO_INHERIT` in
`rt_watchdog.c` (`pthread_mutexattr_setprotocol`).

## Step 6 — Analyse a real trace

```sh
# on target:
tracelogger -f /tmp/trace.kev -s 5
traceprinter -f /tmp/trace.kev > /tmp/trace.txt
# convert + analyse on the host (see docs/TRACE_FORMAT.md for the mapping):
python3 -m qrtguard traceprinter-to-csv trace.txt --out trace.csv
python3 -m qrtguard check-trace trace.csv
python3 -m qrtguard report --out report.html
```

Note: the default `traceprinter` format carries no thread priority,
so a long BLOCK in a real trace is reported as `long_block` evidence,
not as a priority inversion — the inversion verdict needs priorities,
which the simulator trace (`demo --trace-out`) provides.

## What you learned

- How to get free QNX 8.0, build and boot a QNX image in QEMU.
- QNX fixed-priority preemptive scheduling, and why a low-priority
  mutex holder can delay a high-priority thread (priority inversion).
- How priority inheritance bounds that wait to the critical section.
- How to capture a kernel trace with `tracelogger` and read it with
  a host tool instead of eyeballing `traceprinter` output.

## Status note

Steps 1–3 and 6 (real-trace conversion) are documented from the
official QNX guides and community codelabs, but have **not yet been
replayed end-to-end in this workspace** — they need the myQNX account
and SDP download. The converter itself (`traceprinter-to-csv`) is
implemented and tested against a fixture grounded in the official
`traceprinter` docs (`examples/traceprinter-sample.txt`); it still
needs a real QEMU trace to confirm the SDP build's exact output.
Steps 5 (host tool) is verified: 31/31 tests pass,
demo numbers reproduced 2026-12-11. If a step fails for you, the host
tool still runs without any QNX install (`python3 -m qrtguard demo`).
