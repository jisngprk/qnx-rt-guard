"""QNX RT-Guard — host-side real-time watchdog for QNX 8.0.

Host tool (Linux/macOS/Windows, Python 3.10+, no third-party deps).
It analyses QNX kernel-trace exports, simulates QNX fixed-priority
preemptive scheduling with priority inheritance, detects deadline
misses / jitter / priority inversion, and validates QNX buildfiles.
The companion C agent in ../target/ runs on QNX 8.0 (QEMU or hardware).
"""
__version__ = "0.2.0"
