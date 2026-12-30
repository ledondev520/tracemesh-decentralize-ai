#!/usr/bin/env python3
"""Independent zero-dependency offline TraceMesh receipt verifier."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from trace_mesh.protocol import verify_receipt  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a redacted TraceMesh v2 receipt offline")
    parser.add_argument("receipt", type=Path, help="receipt JSON path")
    parser.add_argument("--min-providers", type=int, default=3)
    parser.add_argument("--min-quorum", type=int, default=2)
    args = parser.parse_args(argv)
    try:
        value = json.loads(args.receipt.read_text(encoding="utf-8"))
        result = verify_receipt(value, min_providers=args.min_providers, min_quorum=args.min_quorum)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)]}, sort_keys=True))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result.get("valid") else 1


if __name__ == "__main__":
    raise SystemExit(main())
