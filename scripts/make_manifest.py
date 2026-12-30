"""Write a self-excluding SHA-256 manifest for the deliverable directory."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    output = root / "SHA256SUMS.txt"
    rows = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path == output or ".git" in path.parts:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        rows.append(f"{digest}  ./{path.relative_to(root).as_posix()}")
    output.write_text("\n".join(rows) + "\n")
    print(f"manifest={output} files={len(rows)}")


if __name__ == "__main__":
    main()
