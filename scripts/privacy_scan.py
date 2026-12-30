"""Fail closed on obvious secrets, emails, and machine-private paths."""

from __future__ import annotations

import re
import sys
from pathlib import Path

PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "private_key": re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"),
    "cloud_key": re.compile(r"\b(?:sk-[A-Za-z0-9]|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,})"),
    "machine_path": re.compile(r"/(?:Users|home|private)/[A-Za-z0-9_.-]+"),
}


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    hits = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name in {"SHA256SUMS.txt"} or ".git" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in PATTERNS.items():
            for match in pattern.finditer(text):
                hits.append(f"{label}:{path.relative_to(root)}:{match.group(0)}")
    if hits:
        print("\n".join(hits))
        return 1
    print(f"privacy_scan=PASS files={sum(1 for p in root.rglob('*') if p.is_file())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
