#!/bin/sh
# capture_evidence.sh — record verbatim transcripts of every host-side
# command a judge (or the demo video) can run without QNX SDP.
#
# Output: evidence/transcripts/<name>.txt, each with a header (UTC date,
# exact command, git commit). These transcripts are the on-screen lines
# docs/VIDEO_EVIDENCE.md quotes for the Version B video — Park reads
# them, records them, and nothing in them is invented: a transcript
# that fails is kept as a failure, never edited into a success.
# Exit code is 0 if every transcript was captured (a command whose
# own exit code is 1 — demo --no-inheritance is FAIL by design — is
# still a successful capture).
set -u
cd "$(dirname "$0")/.."
OUT="evidence/transcripts"
mkdir -p "$OUT"
COMMIT=$(git rev-parse --short HEAD 2>/dev/null || echo "no-git")
WORKTREE=$(test -z "$(git status --porcelain)" && echo clean || echo "uncommitted changes included")
DATE=$(date -u "+%Y-%m-%d %H:%M UTC")

capture() {
    name="$1"; shift
    file="$OUT/$name.txt"
    {
        echo "command: $*"
        echo "captured: $DATE"
        echo "base commit: $COMMIT"
        echo "worktree: $WORKTREE"
        echo "---"
        "$@"
        rc=$?
        echo "---"
        echo "exit: $rc"
    } > "$file" 2>&1
    echo "captured $file"
}

capture tour python3 -m qrtguard tour
capture timeline-on python3 -m qrtguard timeline
capture timeline-off python3 -m qrtguard timeline --no-inheritance
capture demo-on python3 -m qrtguard demo
capture demo-off python3 -m qrtguard demo --no-inheritance
capture loop python3 -m qrtguard loop
capture check-trace python3 -m qrtguard check-trace examples/trace-demo.csv
capture traceprinter python3 -m qrtguard traceprinter-to-csv examples/traceprinter-sample.txt --out /tmp/qnx_evidence_tp.csv
capture check-buildfile python3 -m qrtguard check-buildfile target/qnx-demo.build
capture status python3 -m qrtguard status
capture build-linux sh scripts/build_linux.sh
capture report python3 -m qrtguard report --out /tmp/qnx_evidence_report.html
capture verify sh scripts/verify.sh
echo "evidence: $(ls "$OUT" | wc -l) transcripts in $OUT"
