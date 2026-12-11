# QEMU verification procedure — QNX 8.0 (x86_64)

> **Status: NOT yet replayed in this workspace.** No myQNX account / SDP 8.0
> here, so `qcc`, `mkqnximage` and QEMU have never run on this project.
> This procedure is compiled from two independent second-hand sources
> that both replayed it end-to-end, and it is written so Park can run it
> verbatim and send the logs back. Do **not** present any number from
> this file as measured — every QNX number in it is a blank to fill in.
>
> Sources: JetBrains CLion blog, "Getting Started With QNX Projects in
> CLion" (2026-11-30) — `mkqnximage --type=qemu --arch=x86_64`, then
> `mkqnximage --run`, SSH on localhost; and dev.to, "Run QNX 8.0 on
> Windows with WSL2 and capture your first kernel trace" (steps 4–7
> replayed 2026-11-09) — `mkqnximage --type=qemu --arch=x86_64
> --ssh-ident=$HOME/.ssh/id_ed25519.pub --build` in `~/qnxvm`, then a
> launch script / SSH on localhost:2222. Where the two disagree, both
> variants are given below and the one that works is the one to keep.

## 0. Prerequisites (Park steps — account required)

1. myQNX account at <https://www.qnx.com/getqnx>, free QNX Everywhere
   licence **accepted + deployed** in myQNX License Manager
   (accept alone is not enough).
2. QNX SDP 8.0 installed via QNX Software Center into `~/qnx800`
   (~6.4 GB). Verify: `source ~/qnx800/qnxsdp-env.sh && which qcc mkqnximage`
   prints both paths.
3. Host: Ubuntu 22.04/24.04 (or WSL2 Ubuntu 24.04), ~10 GB free disk.
   `sudo apt install -y qemu-system-x86 bridge-utils`
   (`bridge-utils` is only needed by `mkqnximage --run`'s network check;
   if the bridge route fails, use the user-mode networking variant in §3).
4. An SSH key for the target: `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519`
   (no passphrase, or remember it — the target login uses this key).

## 1. Build the target binary with qcc

```sh
source ~/qnx800/qnxsdp-env.sh
qcc -Vgcc_ntox86_64 -Wall -Wextra -o rt_watchdog target/rt_watchdog.c -lsocket
# or: sh scripts/build_qnx.sh   (does the same, then the image step)
```

Expected: no warnings, `rt_watchdog` binary produced. **If qcc fails,
stop and send the full compiler output back** — that is the fixable
failure, and guessing past it wastes the session.

Record: `qcc --version` output and the SDP build number shown in
QNX Software Center (e.g. Build 141 in the dev.to replay).

## 2. Build the QEMU image (stock image first)

Build the **stock** image first — it is the known-good path. The custom
buildfile `target/qnx-demo.build` is a second step (§4), not the first.

```sh
source ~/qnx800/qnxsdp-env.sh
mkdir -p ~/qnxvm && cd ~/qnxvm
~/qnx800/host/common/mkqnximage/qemu/check-net   # host network sanity check (JetBrains route)
mkqnximage --type=qemu --arch=x86_64 --ssh-ident=$HOME/.ssh/id_ed25519.pub --build
```

Notes:

- `--ssh-ident=` needs `$HOME`, not `~` — the shell does not expand `~`
  after `=` in the middle of an argument.
- Known gotcha (reported by two independent Devpost projects): the stock
  image's `sshd` can die at boot because `sshd-auth` is missing from the
  image. If SSH fails after boot, add the symlinks/files below and
  rebuild — do **not** rebuild after you have created files in `/data`,
  a rebuild wipes that partition:
  ```sh
  cat >> local/snippets/ifs_env.custom <<'EOF'
  procmgr_symlink /system/bin/sshd-session /usr/libexec/sshd-session
  procmgr_symlink /system/bin/sshd-auth /usr/libexec/sshd-auth
  EOF
  cat >> local/snippets/system_files.custom <<'EOF'
  bin/sshd-auth=usr/libexec/sshd-auth
  EOF
  mkqnximage --build
  ```

## 3. Boot in QEMU and run the watchdog

Preferred (bridge networking, JetBrains route):

```sh
source ~/qnx800/qnxsdp-env.sh
cd ~/qnxvm
mkqnximage --run
# wait for "Startup complete" in the console, then in another terminal:
ssh -p 2222 root@localhost
```

If `mkqnximage --run` fails on networking (no bridge / no root / WSL2
without a bridge): use QEMU user-mode networking instead — start the
same QEMU command `mkqnximage`'s run step builds, with `-netdev user`
and a host-forward to the target sshd (port 2222). Other Devpost
projects report this boots in ~10 s on an IvyBridge CPU model; do not
spend more than 15 minutes fighting the bridge before switching.

On the target (over SSH, or in the QEMU console):

```sh
scp -P 2222 rt_watchdog root@localhost:/data/rt_watchdog
ssh -p 2222 root@localhost '/data/rt_watchdog'
```

The watchdog auto-start line in `target/qnx-demo.build` does **not**
apply to the stock image — on the stock image the manual run above is
the procedure. Expected output (exact lines to copy back):

```text
sensor: 200 samples sent via MsgSend, max period jitter <N> ns, late replies 0
control: received 200 samples via MsgReceive, replied 200 verdicts
logger: done
rt_watchdog: max sensor period jitter <N> ns, late replies 0 (QNX target: see README)
```

Shut down with Ctrl+A then X in the console, or `mkqnximage --stop`
from `~/qnxvm` in another terminal.

## 4. Custom buildfile (`target/qnx-demo.build`) — second step, unverified

`target/qnx-demo.build` copies `rt_watchdog` into the image and
auto-starts it (`/proc/boot/rt_watchdog &` in `.script`, shell stays
open afterwards). **How `mkqnximage` consumes a custom `.build` file
has not been verified anywhere in this workspace** — the script
`scripts/build_qnx.sh` runs `mkqnximage --build` from `target/`, but
whether that picks up `qnx-demo.build` as the image's IFS is
unconfirmed. Do not treat a successful `mkqnximage --build` in
`target/` as proof the auto-start works. Verify it only after §3
works: boot the resulting image, check whether `rt_watchdog` output
appears without a manual run, and report which of the two happened.
If the custom buildfile does not integrate, the stock-image + SSH
deploy path in §3 is the submission path — it demonstrates the same
binary on the same QNX 8.0 target.

## 5. Capture a real trace (optional, for the converter)

On the target:

```sh
tracelogger -f /tmp/trace.kev -s 5
traceprinter -f /tmp/trace.kev > /tmp/trace.txt
```

Copy `trace.txt` to the host and run:

```sh
python3 -m qrtguard traceprinter-to-csv trace.txt --out trace.csv
python3 -m qrtguard check-trace trace.csv
```

Send `trace.txt` back as well — the converter was tested only against
the fixture `examples/traceprinter-sample.txt`, and a real SDP build's
exact `traceprinter` output is the remaining unconfirmed input.

## 6. What to send back to the agent (copy-paste checklist)

Park: paste the whole terminal output, or at minimum these fields —
the agent replaces the `[QEMU: …]` placeholder in `docs/SUBMISSION.md`
and the QEMU row in `README.md` from exactly these values, nothing else.

- [ ] `qcc --version` output: ____________________
- [ ] SDP build number (QNX Software Center): ____________________
- [ ] `mkqnximage --build` result: OK / FAILED (paste error if failed)
- [ ] Boot method that worked: `mkqnximage --run` / user-mode networking
- [ ] Target `uname -a`, `./rt_watchdog`, then `echo $?` (full stdout/stderr).
- [ ] `rt_watchdog` output lines (all four, verbatim; jitter is NOT validated):
      `sensor: … max period jitter ______ ns, late replies ______`
      `control: received ______ samples via MsgReceive, replied ______ verdicts`
- [ ] `tracelogger`/`traceprinter` output file attached? yes / no
- [ ] Anything that differed from this document (exact command + output)

**Do not quote the Linux smoke-test jitter** (~57–76 ms, varies per run,
non-real-time shared VM) as a QNX number anywhere — it is not one.

Wave 2 audit: use PHASE2.md §7.8 for the exact field mapping. The current
QNX code subtracts a nanosecond period from raw ClockCycles ticks, so its
printed jitter must not enter the submission as ns. Record it verbatim in
the raw log only. The late-replies counter detects sequence mismatches,
not missed deadlines. Version A can report a completed message exchange
without claiming timing validation.
