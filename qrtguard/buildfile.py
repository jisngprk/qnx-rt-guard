"""Validate a QNX 8.0 buildfile (.build) / image description.

A QNX boot image is described by a buildfile: `[type=link]`,
`[virtual=...]`, binaries, `[data=...]` etc. The watchdog checks the
things that most often break a first QEMU boot (from the QNX SDP 8.0
Quick Start Guide and the mkqnximage examples):
- a `startup` / procnto line is present;
- required binaries (procnto, the startup-* binary, libc) are named;
- the QNX version / target / toolchain are stated in comments or in
  the file, so a judge can reproduce the build;
- no absolute host paths that only exist on the author's machine.
This is a *static* check — it does not replace `mkqnximage --build`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class BuildfileCheck:
    ok: bool
    issues: list[str] = field(default_factory=list)
    info: dict = field(default_factory=dict)


def validate_buildfile(text: str) -> BuildfileCheck:
    issues: list[str] = []
    info: dict = {}
    if "procnto" not in text:
        issues.append("no 'procnto' (QNX microkernel / process manager) line found")
    if not re.search(r"startup-\w+", text):
        issues.append("no 'startup-*' binary (e.g. startup-x86_64) found")
    if "[type=link]" not in text and "[virtual=" not in text:
        issues.append("no buildfile directives ([type=link] / [virtual=...]) found — is this a QNX buildfile?")
    m = re.search(r"QNX\s+(?:SDP\s+)?8\.0(?:\.\d+)?", text)
    info["qnx_version_mentioned"] = bool(m)
    if not m:
        issues.append("QNX version not stated in the buildfile (write e.g. '# QNX SDP 8.0, target qemu x86_64, qcc -Vgcc_ntox86_64')")
    m2 = re.search(r"(qemu|x86_64|aarch64|raspberry|raspi|rpi5)", text, re.I)
    info["target_mentioned"] = m2.group(1) if m2 else None
    if not m2:
        issues.append("target (QEMU / hardware) not stated in the buildfile")
    if re.search(r"/home/[a-z_][a-z0-9_-]*/", text):
        issues.append("absolute /home/... host path found — use $QNX_TARGET-relative paths so the build reproduces")
    if "libc.so" not in text and "libc" not in text:
        issues.append("no libc reference found (most QNX apps link it; check the buildfile is complete)")
    return BuildfileCheck(ok=not issues, issues=issues, info=info)
