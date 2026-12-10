# Trace format + capturing a real QNX trace

## Format accepted by `qrtguard check-trace`

CSV with header `timestamp_us,event,thread,priority,detail`:

```csv
timestamp_us,event,thread,priority,detail
0,RUN,sensor,30,
100,BLOCK,sensor,30,waiting dose_mutex
2000,RUN,sensor,30,resumed
```

or JSONL, one object per line with the same fields.
Events: `RUN, READY, BLOCK, PREEMPT, MSG_SEND, MSG_REPLY, INTR, TIMER,
MUTEX_LOCK, MUTEX_UNLOCK`. Unknown events are kept and reported as
warnings, not silently dropped. Timestamps must be monotonic;
backwards jumps are reported as warnings.

## Converting a real traceprinter export

`traceprinter` output is **not** CSV — it looks like this (QNX 8.0
`traceprinter` docs, default format `t:0x%08c CPU:%02C %-16Z:%-18z`):

```
 TRACE_CYCLES_PER_SEC:: 736629000
t:0x4f81e320 CPU:00 THREAD  :THRUNNING     pid:1 tid:1
t:0x4f854048 CPU:00 THREAD  :THCREATE      pid:1511472 tid:1
```

Convert it with the bundled converter (no QNX install needed):

```sh
python3 -m qrtguard traceprinter-to-csv trace.txt --out trace.csv
python3 -m qrtguard check-trace trace.csv
```

Mapping (`qrtguard/trace.py:parse_traceprinter`):

| traceprinter event | CSV event | Notes |
|---|---|---|
| `THREAD:THRUNNING` | `RUN` | |
| `THREAD:THREADY` | `READY` | |
| `THREAD:THSTOPPED` | `BLOCK` | detail "stopped" |
| `THREAD:THMUTEX` | `BLOCK` | detail "waiting mutex" |
| `THREAD:THSEND` / `THNET_SEND` | `MSG_SEND` | |
| `THREAD:THRECEIVE` | `BLOCK` | detail "waiting message" |
| `THREAD:THREPLY` / `THNET_REPLY` | `MSG_REPLY` | |
| `THREAD:THNANOSLEEP` / `THCONDVAR` / `THSEM` / `THSIGSUSPEND` / `THSIGWAITINFO` / `THWAITPAGE` / `THINTR` | `BLOCK` | detail names the wait |
| `INT_ENTR` / `INT_EXIT` | `INTR` | |
| `KER_CALL:MsgSend*` / `MsgReply*` | `MSG_SEND` / `MSG_REPLY` | |
| `THREAD:THCREATE` / `THDESTROY` / `THJOIN`, `CONTROL:*`, other classes | skipped | counted in a warning |

Timestamps are cycle counts converted with `TRACE_CYCLES_PER_SEC`
from the file header (override with `--cycles-per-sec`), then
normalised so the first event is at 0 us. Thread names come from
`PROCESS:PROCCREATE_NAME` (`name:…` + `pid:…` lines); without one the
thread is labelled `pid<pid>/tid<tid>`. A worked fixture is
`examples/traceprinter-sample.txt` (tested: 6 events, 4000 us).

### What a traceprinter trace cannot prove — read this

The default `traceprinter` format carries **no thread priority**.
The converter therefore emits priority 0 (unknown), and
`analyze_trace` reports long BLOCK waits from such traces as
`long_block` findings — evidence, never labelled a priority
inversion. To get an inversion verdict, re-export with priorities:
the simulator's trace generator (`python3 -m qrtguard demo
--trace-out demo.csv`) writes real QNX priorities, and
`check-trace` flags the same 4 inversions the simulator found
(1050/1650 us, control prio 20). That round-trip is tested
(`tests/test_qrtguard.py::TestDemoTrace`).

## Capturing a real trace on QNX 8.0 (target)

```sh
# on the QNX target (QEMU or hardware)
tracelogger -f /tmp/trace.kev -s 5   # record 5 s of kernel events
traceprinter -f /tmp/trace.kev > /tmp/trace.txt
```

Then convert as above. (미확인: 실제 tracelogger 출력으로의 변환은
QEMU 부팅 검증 후 실제 출력으로 재확인할 것 — 변환기는 공식 문서
포맷 기준으로 작성됐고, SDP 빌드별 출력 차이는 경고로 보고됨.)

## What the analysis claims — and does not claim

`analyze_trace()` is conservative: it flags only what the trace
*shows* (e.g. a prio ≥ 20 thread BLOCKED for longer than the jitter
budget before its next RUN) and labels the finding as trace evidence,
not a proven root cause. Root-cause confirmation needs the mutex
holder in the same window, which is what the simulator + the target
agent's `dose_mutex` scenario provide.
