| Step | Input command | Expected output | Actual output | Execution time |
|---|---|---|---|---|
| 1 | `python3 -m qrtguard tour` (automatic step 1) | sensor 30/1ms, control 20, telemetry 15, logger 10; control/logger share dose_mutex | Matches; see tour-after.txt Step 1 | 0.000053 s |
| 2 | `python3 -m qrtguard tour` (automatic step 2) | FAIL; 4 × 1650 us UNBOUNDED; 0 deadline misses | Matches; see tour-after.txt Step 2 | 0.314039 s |
| 3 | `python3 -m qrtguard tour` (automatic step 3) | WARN; 4 bounded waits, 1050–1650 us | Matches; see tour-after.txt Step 3 | 0.093906 s |
| 4 | `python3 -m qrtguard tour` (automatic step 4) | 100-column ASCII; x waiter, # running holder, m preempted holder | Matches; see tour-after.txt Step 4 | 0.000835 s |
| 5 | `python3 -m qrtguard tour` (automatic step 5) | WARN; 4 wait findings; no simulator jitter findings | Matches; see tour-after.txt Step 5 | 0.001223 s |
| 6 | `python3 -m qrtguard tour` (automatic step 6) | HTML at /tmp/qrtguard-tour-report.html; SVG + findings + evidence limits | Matches; see tour-after.txt Step 6 | 0.015689 s |
| 7 | `python3 -m qrtguard tour` (automatic step 7) | QEMU unverified; Linux stub 200/200, 0 sequence mismatches | Matches; see tour-after.txt Step 7 | 0.000757 s |
