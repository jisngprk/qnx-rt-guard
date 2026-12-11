# QNX RT-Guard — build & verification entry points
#
# Host-side (no QNX install needed): test, demo, trace, report, linux, verify
# QNX-side (needs Park's myQNX account + SDP 8.0): qnx  (fails closed, exit 2, without it)

.PHONY: test demo timeline tour status loop trace report linux verify qnx clean

test:    ## run the unit tests (45)
	python3 -m unittest discover -s tests

demo:    ## run the infusion-pump demo, inheritance ON vs OFF
	python3 -m qrtguard demo
	python3 -m qrtguard demo --no-inheritance; true

timeline: ## ASCII schedule timeline (inheritance ON vs OFF)
	python3 -m qrtguard timeline
	python3 -m qrtguard timeline --no-inheritance; true

tour:    ## guided 5-minute walkthrough for a judge
	python3 -m qrtguard tour

status:  ## honest status: verified vs not-yet-verified, with evidence
	python3 -m qrtguard status

loop:    ## autonomous watchdog loop: detect, prescribe, re-verify
	python3 -m qrtguard loop

trace:   ## demo trace round-trip + traceprinter fixture conversion
	python3 -m qrtguard demo --trace-out /tmp/demo.csv; true
	python3 -m qrtguard check-trace /tmp/demo.csv
	python3 -m qrtguard traceprinter-to-csv examples/traceprinter-sample.txt --out /tmp/tp.csv
	python3 -m qrtguard check-trace /tmp/tp.csv

report:  ## regenerate report.html
	python3 -m qrtguard report --out report.html

linux:   ## Linux smoke build + run of the target agent (logic only)
	sh scripts/build_linux.sh

verify:  ## everything verifiable without a myQNX account
	sh scripts/verify.sh

qnx:     ## qcc compile + mkqnximage (needs SDP 8.0; exit 2 with Park steps if absent)
	sh scripts/build_qnx.sh

clean:
	rm -f /tmp/rt_watchdog_linux /tmp/demo.csv /tmp/tp.csv
