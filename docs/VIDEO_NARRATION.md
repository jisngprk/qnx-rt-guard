# Version B video narration

This is the silent slideshow Version B, `demo-video.mp4`. Park should voice over this script, or re-record Version A if QEMU lands and actual build, boot, and completed run logs are reviewed. No QEMU execution has been verified.

Timing is exact: 00:00–02:30. The narration follows `docs/DEMO_SCRIPT.md` Version B, with the requested separate inheritance-ON slide. All result numbers below are extracted from the captured transcripts. Displayed terminal excerpts preserve source text with visual line wrapping; headings and caveats are editorial. Linux jitter is excluded.

## Slide 1 — 00:00–00:18

In this simulator example, control waits for a mutex held by logger. RT-Guard shows when telemetry extends that wait. Here is an infusion-pump controller: sensor, dose control, telemetry, logger, and one shared mutex.

Source: evidence/transcripts/tour.txt • Simulator example

## Slide 2 — 00:18–00:40

Without priority inheritance, the dose thread waits 1650 microseconds — unbounded. The simulator verdict is FAIL. There are 4 inversions; both runs still have 0 deadline misses. These are simulated timings, not measurements from QNX.

Source: evidence/transcripts/demo-off.txt • All timing is simulated

## Slide 3 — 00:40–01:02

With inheritance, every wait is bounded by the critical section. The 4 waits range from 1050 to 1650 microseconds in this model. The verdict remains WARN. Inheritance bounds the waits; it does not eliminate all scheduling risks.

Source: evidence/transcripts/demo-on.txt • All timing is simulated

## Slide 4 — 01:02–01:26

Look at the timeline, don't take my word for it. Without inheritance, telemetry jumps ahead of the mutex holder while control waits. With inheritance, every wait is bounded by the critical section. One mutex attribute — that's the whole fix in this model. The blocked control row makes the difference visible.

Sources: evidence/transcripts/timeline-off.txt, timeline-on.txt • Verbatim excerpts

## Slide 5 — 01:26–01:50

QEMU execution remains unverified. The host stub and Linux smoke test exercise send/receive/reply rendezvous semantics. The captured result reads: “Linux smoke test OK: 200 MsgSend/MsgReceive round-trips, 0 late replies.” Here, late means sequence mismatches. QNX verification is waiting for the myQNX account and SDP 8.0.

Sources: evidence/transcripts/build-linux.txt, status.txt • No QNX timing claim

## Slide 6 — 01:50–02:14

The CSV analysis recovers the 4 wait windows. This demo trace is simulator-derived, labelled as such; real QNX trace conversion is still unverified. A trace without priorities reports long waits, not priority inversion. The report retains WARN. This is a recorded status table, not automatic QEMU detection.

Sources: evidence/transcripts/{check-trace,report,status,verify}.txt • Excerpts

## Slide 7 — 02:14–02:30

Inheritance bounds the waits in this model. The report shows all 4 windows and the remaining WARN verdict. Code and codelab are linked in the repository. QEMU verification is not yet done.

Version B • Silent slideshow • Repository URL supplied for the closing card

The closing URL is user-supplied; publication of the repository has not been checked. The platform tagline describes the intended target, not verified QEMU execution. The Python host tool’s zero-dependency claim does not describe this video builder, which uses Pillow and ffmpeg.
