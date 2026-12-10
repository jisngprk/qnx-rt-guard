#!/bin/sh
# build_qnx.sh — qcc compile + mkqnximage QEMU image build.
# NEEDS: QNX SDP 8.0 installed (Park step: myQNX account, free
# QNX Everywhere licence accept + deploy, QNX Software Center install
# into ~/qnx800). Without qcc this script fails closed with exit 2
# and prints exactly what Park has to do — it never pretends the
# QNX build passed.
set -u
cd "$(dirname "$0")/.."
if [ -f "$HOME/qnx800/qnxsdp-env.sh" ]; then
    # shellcheck disable=SC1091
    . "$HOME/qnx800/qnxsdp-env.sh"
fi
if ! command -v qcc >/dev/null 2>&1; then
    cat <<'EOF'
QNX BUILD NOT POSSIBLE HERE (exit 2) — no qcc / SDP 8.0 found.
Park steps (see RESEARCH.md §7, steps 2-4):
  1. https://www.qnx.com/getqnx — myQNX account + free QNX Everywhere
     licence, accept + deploy in myQNX License Manager.
  2. Install QNX SDP 8.0 via QNX Software Center into ~/qnx800.
  3. Re-run: sh scripts/build_qnx.sh
EOF
    exit 2
fi
qcc -Vgcc_ntox86_64 -Wall -Wextra -o /tmp/rt_watchdog target/rt_watchdog.c -lsocket
echo "qcc compile OK: /tmp/rt_watchdog"
if command -v mkqnximage >/dev/null 2>&1; then
    (cd target && mkqnximage --type=qemu --arch=x86_64 --build)
    cat <<'EOF'
mkqnximage OK.
Next — boot and run (full procedure: docs/QEMU.md §2-3):
  1. cd to the directory holding the built image, then: mkqnximage --run
     (wait for "Startup complete"; if the bridge network check fails,
     use the user-mode-networking variant in docs/QEMU.md §3).
  2. ssh -p 2222 root@localhost, copy the binary over and run it:
       scp -P 2222 /tmp/rt_watchdog root@localhost:/data/rt_watchdog
       ssh -p 2222 root@localhost '/data/rt_watchdog'
  3. Copy back the 4 output lines verbatim (sensor jitter ns, late
     replies, control received/replied counts) — they replace the
     [QEMU: ...] placeholder in docs/SUBMISSION.md.
NOTE: whether this mkqnximage run consumed target/qnx-demo.build
(custom buildfile, auto-start) is UNVERIFIED. The stock-image + SSH
deploy path above is the known-good route; the buildfile auto-start
is a second step (docs/QEMU.md §4). A successful mkqnximage build
alone is not proof the watchdog auto-starts at boot.
EOF
else
    echo "qcc OK, but mkqnximage not found — install the full SDP 8.0 and re-run."
    exit 2
fi
