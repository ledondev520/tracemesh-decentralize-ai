#!/usr/bin/env python3
"""Create the deterministic redacted receipt used by tests and the static demo."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from trace_mesh.demo import make_demo_receipt  # noqa: E402


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "examples" / "receipt.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        __import__("json").dumps(make_demo_receipt().to_dict(), ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(output)
