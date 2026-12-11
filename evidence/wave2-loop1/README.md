# Wave 2 Loop 1 evidence

Run from the repository root. Each `.txt` log contains the command,
combined stdout/stderr, and the process exit code. `*-before.txt` records
the first suite run; `*-after.txt` records verification after the wording
and unclosed-file fixes. See PHASE2.md §9 for findings and scope.

Reproduction commands:

```sh
python3 -m qrtguard demo
python3 -m qrtguard demo --no-inheritance
python3 -m evidence.wave2-loop1.check_rendering
python3 -m evidence.wave2-loop1.check_capture
python3 -m unittest discover -s tests
sh scripts/verify.sh
sh scripts/build_linux.sh
grep -nE 'MsgSend|MsgReceive|MsgReply' target/rt_watchdog.c target/qnx_stubs.h
grep -n -A 8 '\[+script\]' target/qnx-demo.build
python3 -m qrtguard check-buildfile target/qnx-demo.build
```

`check_rendering.py` checks the existing CSV and report without replacing
them. ASCII is checked at full time resolution to avoid bucket sampling
hiding a mislabel. SVG/report checks use the same SimResult, since these
renderers do not accept CSV input.

`check_capture.py` extracts and executes the actual shell capture function
unchanged, directing output to `capture-probe/` so earlier video evidence
is preserved. It checks ON/OFF exits and an arbitrary exit 7.

All C execution here is a Linux host-stub smoke test. No QNX build or
QEMU execution is claimed. The printed “late replies” value is a sequence
mismatch counter, not a measurement of replies missing a deadline.
