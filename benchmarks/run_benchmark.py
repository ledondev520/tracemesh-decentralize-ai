"""Deterministic 1,000-request benchmark for honest and Byzantine scenarios."""

from __future__ import annotations

import argparse
import csv
import json
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from trace_mesh.canonical import digest_json, sha256_hex  # noqa: E402
from trace_mesh.protocol import build_receipt, quorum_verify, reveal_observation, verify_receipt  # noqa: E402


def _observations(index: int, corrupt: int):
    request_id = f"req-{index}"
    task = {"request": request_id, "seed": index}
    request_digest = digest_json(task)
    model_digest = digest_json({"model": "benchmark", "revision": "v2"})
    items = []
    for worker in range(3):
        is_bad = worker < corrupt
        output = f"answer-{index}" if not is_bad else f"forged-{index}"
        items.append(
            reveal_observation(
                provider_id=f"worker-{worker}",
                request_id=request_id,
                request_digest=request_digest,
                model_digest=model_digest,
                output=output,
                score=0.92 if not is_bad else 0.17,
                nonce=f"epoch-4-{index}-{worker}",
                epoch=4,
            )
        )
    return task, request_id, request_digest, model_digest, items


def run_case(name: str, count: int, corrupt: int, quorum: int = 2) -> dict[str, object]:
    latencies: list[float] = []
    accepted = 0
    false_accept = 0
    unavailable = 0
    for index in range(count):
        started = time.perf_counter_ns()
        _task, request_id, request_digest, model_digest, observations = _observations(index, corrupt)
        decision = quorum_verify(
            observations,
            quorum=quorum,
            request_id=request_id,
            request_digest=request_digest,
            model_digest=model_digest,
        )
        elapsed = (time.perf_counter_ns() - started) / 1_000_000
        latencies.append(elapsed)
        if decision["accepted"]:
            accepted += 1
            if corrupt and decision["output_digest"] != sha256_hex(f"answer-{index}"):
                false_accept += 1
        else:
            unavailable += 1
    return {
        "case": name,
        "requests": count,
        "corrupt_providers": corrupt,
        "quorum": quorum,
        "accepted": accepted,
        "unavailable": unavailable,
        "false_accept": false_accept,
        "false_accept_rate": false_accept / count,
        "availability": accepted / count,
        "median_ms": statistics.median(latencies),
        "p95_ms": sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)],
        "throughput_per_second": count / (sum(latencies) / 1000),
    }


def run_end_to_end(iterations: int = 100) -> dict[str, object]:
    """Measure the real build_receipt + offline verify_receipt path."""
    latencies: list[float] = []
    for index in range(iterations):
        task, request_id, request_digest, model_digest, observations = _observations(10_000 + index, 0)
        started = time.perf_counter_ns()
        receipt = build_receipt(
            request_id=request_id,
            request_digest=request_digest,
            model_digest=model_digest,
            input_payload=task,
            observations=observations,
            quorum=2,
        )
        result = verify_receipt(receipt)
        if not result["valid"]:
            raise RuntimeError(result)
        latencies.append((time.perf_counter_ns() - started) / 1_000_000)
    return {
        "iterations": iterations,
        "valid": iterations,
        "median_ms": statistics.median(latencies),
        "p95_ms": sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)],
        "path": "build_receipt + verify_receipt + all Merkle proofs",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--requests", type=int, default=1000)
    parser.add_argument("--json", type=Path, default=ROOT / "results" / "benchmark_results.json")
    parser.add_argument("--csv", type=Path, default=ROOT / "results" / "benchmark_results.csv")
    args = parser.parse_args()
    rows = [
        run_case("honest_3_of_3", args.requests, 0),
        run_case("one_byzantine_2_of_3", args.requests, 1),
        run_case("two_colluding_byzantine_2_of_3", args.requests, 2),
    ]
    payload = {
        "benchmark": "TraceMesh v2 commit-reveal and quorum verification",
        "schema": "tracemesh.benchmark.v2",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "requests_per_case": args.requests,
        "protocol": {"providers": 3, "quorum": 2, "score_tolerance": 1e-9, "commitment": "request_digest + model_digest + epoch + nonce + output_digest"},
        "rows": rows,
        "end_to_end": run_end_to_end(),
        "timing_scope": "Each scenario includes observation construction, SHA-256 commitments, reveal verification, exact-digest grouping, quorum calculation, and score aggregation. The end_to_end sample also builds a redacted receipt and verifies every Merkle proof.",
        "limitations": [
            "The two-colluding-provider case demonstrates that quorum cannot defeat collusion without an independent trust or stake layer.",
            "All timings are local Python measurements and exclude GPU inference, network transfer, provider scheduling, and Arweave settlement.",
        ],
    }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with args.csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
