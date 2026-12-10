#!/bin/sh
# build_linux.sh — Linux smoke test of target/rt_watchdog.c.
# Logic + message-passing sequence only. Timing from this build is
# LINUX timing and must never be quoted as QNX timing (see README).
set -eu
cd "$(dirname "$0")/.."
gcc -Wall -Wextra -I target -o /tmp/rt_watchdog_linux target/rt_watchdog.c -lpthread
timeout 60 /tmp/rt_watchdog_linux | tee /tmp/rt_watchdog_linux.log
grep -q "received 200 samples via MsgReceive" /tmp/rt_watchdog_linux.log
grep -q "200 samples sent via MsgSend" /tmp/rt_watchdog_linux.log
grep -q "late replies 0" /tmp/rt_watchdog_linux.log
echo "Linux smoke test OK: 200 MsgSend/MsgReceive round-trips, 0 late replies."
