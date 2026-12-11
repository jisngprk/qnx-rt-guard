# Wave 2 Loop 2 evidence

Run from the repository root. `unit.txt` records the separate 41-test run.
`../transcripts/` contains all 13 commands replayed after code changes,
including `verify.txt` (18/18) and `build-linux.txt` (200/200, 0 sequence
mismatches). Header commits identify the base plus uncommitted changes,
not a claim that the base commit contains this work.

`PYTHONPATH=. python3 evidence/wave2-loop2/check_surfaces.py` checks all
transcript exits, repeats the tour, verifies fixed primary/fallback paths,
and matches SVG blocks and labels against the actual simulator result.
The injected fallback check does not write to /var/tmp.
`surfaces.txt` records the result. Generated report and trace bytes match.

The two placeholder inventories map to PHASE2.md §7.8. Version A is a
fill-from-log template, not captured QEMU evidence. QEMU remains unverified.
The current target's printed jitter is not valid ns on QNX; no such value
was copied into the submission. The unchanged target also requires actual
QNX execution to validate its channel setup and error paths.

Writing audit applied the user-provided, verified Osmani excerpt: one
reader (a judge reproducing the demo), one claim (inheritance bounds these
four waits but does not remove WARN), concrete commands and numbers.
Removed generic product/safety promises and identical-workload claims.
Cliché search has no current-copy matches. The two remaining prohibited
trace-phrase hits in PHASE2 are historical descriptions of a removed claim,
not assertions; historical records were preserved. Remaining real-time
strings are exact CLI verdicts beside measured simulator waits/jitter,
plus the explicit Linux timing exclusion in QEMU.md.
