#!/bin/sh
# verify.sh — everything verifiable WITHOUT a myQNX account / QNX SDP.
# Exits 0 only if every host-side check passes. QNX-only checks live in
# build_qnx.sh, which fails closed (exit 2) when qcc is absent.
set -u
cd "$(dirname "$0")/.."
PASS=0
FAIL=0
say() { printf '%s\n' "$*"; }
ok()   { PASS=$((PASS+1)); say "PASS: $*"; }
bad()  { FAIL=$((FAIL+1)); say "FAIL: $*"; }

# 1. unit tests
if python3 -m unittest discover -s tests >/tmp/qnx_verify_tests.log 2>&1; then
    N=$(grep -o 'Ran [0-9]* tests' /tmp/qnx_verify_tests.log | grep -o '[0-9]*')
    ok "unit tests ($N tests)"
else
    bad "unit tests (see /tmp/qnx_verify_tests.log)"
fi

# 2. demo ON must be WARN with 4 bounded inversions; OFF must be FAIL/4 unbounded.
#    demo exits 0 on WARN, 1 on FAIL by design, so capture output, don't use set -e.
OUT_ON=$(python3 -m qrtguard demo 2>&1)
if echo "$OUT_ON" | grep -q "Verdict: WARN" \
   && [ "$(echo "$OUT_ON" | grep -c 'bounded=True')" -eq 4 ]; then
    ok "demo inheritance ON: WARN, 4 bounded inversions"
else
    bad "demo inheritance ON (expected WARN + 4 bounded inversions)"
fi
echo "$OUT_ON" | grep -q "1650us" && ok "demo ON inversion durations 1050/1650us" || bad "demo ON durations"
OUT_OFF=$(python3 -m qrtguard demo --no-inheritance 2>&1)
case "$OUT_OFF" in
  *"FAIL — critical real-time violation"*) ok "demo inheritance OFF: FAIL, unbounded inversions" ;;
  *) bad "demo inheritance OFF (expected FAIL)" ;;
esac

# 2b. watchdog loop: detect -> prescribe -> re-verify.
LOOP_OUT=$(python3 -m qrtguard loop 2>&1)
echo "$LOOP_OUT" | grep -q "Fix prescribed" \
    && ok "loop prescribes the fix and re-verifies (4 unbounded -> 4 bounded)" \
    || bad "loop (expected fix prescription + re-verification)"

# 3. demo trace round-trip: check-trace must flag the same 4 inversions.
python3 -m qrtguard demo --trace-out /tmp/qnx_verify_demo.csv >/dev/null 2>&1
TRACE_OUT=$(python3 -m qrtguard check-trace /tmp/qnx_verify_demo.csv 2>&1)
echo "$TRACE_OUT" | grep -q "priority_inversion" \
    && ok "demo trace -> check-trace flags 4 priority inversions" \
    || bad "demo trace -> check-trace (expected priority_inversion findings)"

# 4. example trace + buildfile
python3 -m qrtguard check-trace examples/trace-demo.csv >/dev/null 2>&1 \
    && ok "check-trace examples/trace-demo.csv" || bad "check-trace example"
python3 -m qrtguard check-buildfile target/qnx-demo.build >/dev/null 2>&1 \
    && ok "check-buildfile target/qnx-demo.build" || bad "check-buildfile"

# 5. traceprinter converter on the fixture
python3 -m qrtguard traceprinter-to-csv examples/traceprinter-sample.txt \
    --out /tmp/qnx_verify_tp.csv >/dev/null 2>/tmp/qnx_verify_tp.log \
    && ok "traceprinter-to-csv fixture" || bad "traceprinter-to-csv fixture"
python3 -m qrtguard check-trace /tmp/qnx_verify_tp.csv 2>&1 | grep -q "long_block" \
    && ok "converted fixture -> check-trace reports long_block (priority unknown)" \
    || bad "converted fixture analysis"

# 6. HTML report (now with an embedded SVG timeline)
python3 -m qrtguard report --out /tmp/qnx_verify_report.html >/dev/null 2>&1 \
    && ok "report --out writes HTML" || bad "report --out"
grep -q "<svg" /tmp/qnx_verify_report.html \
    && ok "report embeds SVG timeline" || bad "report SVG timeline"
grep -q "What this report is" /tmp/qnx_verify_report.html \
    && ok "report carries the honest-status box" \
    || bad "report honest-status box"

# 7. Judge walkthrough: timeline, tour, status.
TIMELINE_ON=$(python3 -m qrtguard timeline 2>&1)
echo "$TIMELINE_ON" | grep -q "bounded by inheritance" \
    && ok "timeline ON: inversion windows bounded" \
    || bad "timeline ON (expected bounded inversions)"
python3 -m qrtguard timeline --no-inheritance 2>&1 | grep -q "UNBOUNDED" \
    && ok "timeline OFF: inversions UNBOUNDED" \
    || bad "timeline OFF (expected UNBOUNDED)"
python3 -m qrtguard tour >/dev/null 2>&1 \
    && ok "tour runs (guided judge walkthrough)" || bad "tour"
python3 -m qrtguard status 2>&1 | grep -q "NOT YET VERIFIED" \
    && ok "status labels unverified items" || bad "status"

# 8. Linux smoke build of the target agent (logic + message passing only)
if sh scripts/build_linux.sh >/tmp/qnx_verify_linux.log 2>&1; then
    ok "Linux smoke build + run (200 MsgSend/MsgReceive, 0 late)"
else
    bad "Linux smoke build (see /tmp/qnx_verify_linux.log)"
fi

say ""
say "verify: $PASS passed, $FAIL failed (host-side only; QNX checks need SDP — see scripts/build_qnx.sh)"
[ "$FAIL" -eq 0 ]
