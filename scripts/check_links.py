#!/usr/bin/env python3
"""Check every HTTP(S) link in Markdown release documents."""

from __future__ import annotations

import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

URL_RE = re.compile(r"https?://[^\s)>'\"]+")


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    urls: dict[str, str] = {}
    for path in sorted(root.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        for url in URL_RE.findall(text):
            urls.setdefault(url.rstrip(".,"), str(path.relative_to(root)))
    failures: list[str] = []
    for url, source in urls.items():
        request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "TraceMesh-link-check/2.0"})
        status = None
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                status = response.status
        except urllib.error.HTTPError as exc:
            status = exc.code
            if status in {403, 405}:
                try:
                    request = urllib.request.Request(url, method="GET", headers={"User-Agent": "TraceMesh-link-check/2.0", "Range": "bytes=0-0"})
                    with urllib.request.urlopen(request, timeout=12) as response:
                        status = response.status
                except urllib.error.HTTPError as get_exc:
                    if get_exc.code in {403, 405}:
                        print(f"{status} {url} (reachable; automated request protected)")
                        continue
                    failures.append(f"{get_exc.code} {url} ({source}; GET fallback)")
                    continue
                except Exception as get_exc:  # noqa: BLE001
                    failures.append(f"{status} {url} ({source}; GET fallback {get_exc})")
                    continue
        except Exception as exc:  # noqa: BLE001
            failures.append(f"ERROR {url} ({source}; {exc})")
            continue
        if status is None or status >= 400:
            failures.append(f"{status} {url} ({source})")
        print(f"{status} {url}")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"link_check=PASS links={len(urls)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
