"""TraceMesh v2 commit-reveal, quorum, and redacted receipt primitives.

Every commitment binds the provider, request digest, model digest, epoch,
nonce, and output digest. Receipts keep only the digest-level reveal evidence.
Raw model outputs are accepted during the private reveal phase but are never
serialized into a receipt.
"""

from __future__ import annotations

import hmac
import math
from collections import Counter
from dataclasses import dataclass
from statistics import median
from typing import Any, Iterable, Mapping

from .canonical import canonical_bytes, digest_json, sha256_hex
from .merkle import MerkleTree, verify_merkle_steps


COMMITMENT_SCHEMA = "tracemesh.commitment.v2"
RECEIPT_SCHEMA = "tracemesh.receipt.v2"
DEFAULT_SCORE_TOLERANCE = 1e-9


def _require_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _require_epoch(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("epoch must be a non-negative integer")
    return value


def validate_score(value: Any, *, name: str = "score") -> float:
    """Normalize a score and reject bools, NaN, Infinity, and out-of-range values."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number between 0 and 1")
    score = float(value)
    if not math.isfinite(score) or score < 0.0 or score > 1.0:
        raise ValueError(f"{name} must be a finite number between 0 and 1")
    return score


def _validate_tolerance(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("score_tolerance must be finite and non-negative")
    tolerance = float(value)
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("score_tolerance must be finite and non-negative")
    return tolerance


def _commitment_payload(
    *,
    provider_id: str,
    request_digest: str,
    model_digest: str,
    output_digest: str,
    epoch: int,
    nonce: str,
) -> dict[str, Any]:
    return {
        "schema": COMMITMENT_SCHEMA,
        "provider_id": _require_text(provider_id, "provider_id"),
        "request_digest": _require_text(request_digest, "request_digest"),
        "model_digest": _require_text(model_digest, "model_digest"),
        "epoch": _require_epoch(epoch),
        "nonce": _require_text(nonce, "nonce"),
        "output_digest": _require_text(output_digest, "output_digest"),
    }


def commit_observation(
    provider_id: str,
    output: str,
    nonce: str,
    *,
    request_digest: str,
    model_digest: str,
    epoch: int = 0,
) -> str:
    """Commit to a private output while binding all replay-relevant context."""
    if not isinstance(output, str):
        raise ValueError("output must be a string")
    return digest_json(
        _commitment_payload(
            provider_id=provider_id,
            request_digest=request_digest,
            model_digest=model_digest,
            output_digest=sha256_hex(output),
            epoch=epoch,
            nonce=nonce,
        )
    )


def commit_observation_digest(
    provider_id: str,
    output_digest: str,
    nonce: str,
    *,
    request_digest: str,
    model_digest: str,
    epoch: int = 0,
) -> str:
    """Recompute a commitment from redacted digest-level reveal evidence."""
    return digest_json(
        _commitment_payload(
            provider_id=provider_id,
            request_digest=request_digest,
            model_digest=model_digest,
            output_digest=output_digest,
            epoch=epoch,
            nonce=nonce,
        )
    )


def verify_commitment(
    provider_id: str,
    output: str,
    nonce: str,
    commitment: str,
    *,
    request_digest: str,
    model_digest: str,
    epoch: int = 0,
) -> bool:
    try:
        expected = commit_observation(
            provider_id,
            output,
            nonce,
            request_digest=request_digest,
            model_digest=model_digest,
            epoch=epoch,
        )
        return isinstance(commitment, str) and hmac.compare_digest(expected, commitment)
    except (TypeError, ValueError):
        return False


def verify_commitment_digest(
    provider_id: str,
    output_digest: str,
    nonce: str,
    commitment: str,
    *,
    request_digest: str,
    model_digest: str,
    epoch: int = 0,
) -> bool:
    try:
        expected = commit_observation_digest(
            provider_id,
            output_digest,
            nonce,
            request_digest=request_digest,
            model_digest=model_digest,
            epoch=epoch,
        )
        return isinstance(commitment, str) and hmac.compare_digest(expected, commitment)
    except (TypeError, ValueError):
        return False


@dataclass(frozen=True)
class Observation:
    provider_id: str
    request_id: str
    request_digest: str
    model_digest: str
    output_digest: str
    score: float
    commitment: str
    epoch: int
    nonce: str
    revealed_output: str | None = None
    metadata: Mapping[str, Any] | None = None

    def to_dict(self, *, include_revealed_output: bool = False, include_metadata: bool = False) -> dict[str, Any]:
        value: dict[str, Any] = {
            "provider_id": self.provider_id,
            "request_id": self.request_id,
            "request_digest": self.request_digest,
            "model_digest": self.model_digest,
            "output_digest": self.output_digest,
            "score": self.score,
            "commitment": self.commitment,
            "epoch": self.epoch,
            "nonce": self.nonce,
        }
        if include_revealed_output:
            value["revealed_output"] = self.revealed_output
        if include_metadata:
            value["metadata"] = dict(self.metadata or {})
        return value


@dataclass(frozen=True)
class Receipt:
    schema: str
    request_id: str
    request_digest: str
    model_digest: str
    input_digest: str
    output_digest: str
    score: float
    providers: tuple[str, ...]
    quorum: int
    observations: tuple[dict[str, Any], ...]
    observation_digests: tuple[str, ...]
    observations_root: str
    observations_leaf_count: int
    merkle_proofs: tuple[dict[str, Any], ...]
    redaction: str
    receipt_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "request_id": self.request_id,
            "request_digest": self.request_digest,
            "model_digest": self.model_digest,
            "input_digest": self.input_digest,
            "output_digest": self.output_digest,
            "score": self.score,
            "providers": list(self.providers),
            "quorum": self.quorum,
            "observations": [dict(item) for item in self.observations],
            "observation_digests": list(self.observation_digests),
            "observations_root": self.observations_root,
            "observations_leaf_count": self.observations_leaf_count,
            "merkle_proofs": [dict(item) for item in self.merkle_proofs],
            "redaction": self.redaction,
            "receipt_digest": self.receipt_digest,
        }


def reveal_observation(
    *,
    provider_id: str,
    request_id: str,
    model_digest: str,
    output: str,
    score: float,
    nonce: str,
    request_digest: str | None = None,
    epoch: int = 0,
    metadata: Mapping[str, Any] | None = None,
) -> Observation:
    """Create a private reveal object. Its raw output never enters a receipt."""
    request_id = _require_text(request_id, "request_id")
    if request_digest is None:
        request_digest = digest_json({"request_id": request_id})
    request_digest = _require_text(request_digest, "request_digest")
    model_digest = _require_text(model_digest, "model_digest")
    _require_epoch(epoch)
    score = validate_score(score)
    if not isinstance(output, str):
        raise ValueError("output must be a string")
    return Observation(
        provider_id=_require_text(provider_id, "provider_id"),
        request_id=request_id,
        request_digest=request_digest,
        model_digest=model_digest,
        output_digest=sha256_hex(output),
        score=score,
        commitment=commit_observation(
            provider_id,
            output,
            nonce,
            request_digest=request_digest,
            model_digest=model_digest,
            epoch=epoch,
        ),
        epoch=epoch,
        nonce=_require_text(nonce, "nonce"),
        revealed_output=output,
        metadata=metadata or {},
    )


def _public_observation(observation: Observation) -> dict[str, Any]:
    """Return the receipt form, intentionally excluding output and metadata."""
    return observation.to_dict()


def _valid_observations(
    observations: Iterable[Observation],
    *,
    request_id: str | None = None,
    request_digest: str | None = None,
    model_digest: str | None = None,
) -> tuple[list[Observation], int, list[str]]:
    valid: list[Observation] = []
    seen: set[str] = set()
    invalid = 0
    errors: list[str] = []
    for observation in observations:
        try:
            if observation.provider_id in seen:
                invalid += 1
                errors.append("duplicate provider_id")
                continue
            if request_id is not None and observation.request_id != request_id:
                invalid += 1
                errors.append("request_id mismatch")
                continue
            if request_digest is not None and observation.request_digest != request_digest:
                invalid += 1
                errors.append("request_digest mismatch")
                continue
            if model_digest is not None and observation.model_digest != model_digest:
                invalid += 1
                errors.append("model_digest mismatch")
                continue
            if observation.revealed_output is None:
                invalid += 1
                errors.append("missing reveal")
                continue
            validate_score(observation.score)
            if not verify_commitment(
                observation.provider_id,
                observation.revealed_output,
                observation.nonce,
                observation.commitment,
                request_digest=observation.request_digest,
                model_digest=observation.model_digest,
                epoch=observation.epoch,
            ):
                invalid += 1
                errors.append("invalid commitment")
                continue
            if sha256_hex(observation.revealed_output) != observation.output_digest:
                invalid += 1
                errors.append("output digest mismatch")
                continue
        except (AttributeError, TypeError, ValueError):
            invalid += 1
            errors.append("malformed observation")
            continue
        valid.append(observation)
        seen.add(observation.provider_id)
    return valid, invalid, errors


def quorum_verify(
    observations: Iterable[Observation],
    *,
    quorum: int = 2,
    score_tolerance: float = DEFAULT_SCORE_TOLERANCE,
    request_id: str | None = None,
    request_digest: str | None = None,
    model_digest: str | None = None,
) -> dict[str, Any]:
    """Verify private reveals and return an auditable quorum decision."""
    if isinstance(quorum, bool) or not isinstance(quorum, int) or quorum < 1:
        raise ValueError("quorum must be a positive integer")
    score_tolerance = _validate_tolerance(score_tolerance)
    observations = list(observations)
    if observations:
        request_id = request_id if request_id is not None else observations[0].request_id
        request_digest = request_digest if request_digest is not None else observations[0].request_digest
        model_digest = model_digest if model_digest is not None else observations[0].model_digest
    valid, invalid, errors = _valid_observations(
        observations,
        request_id=request_id,
        request_digest=request_digest,
        model_digest=model_digest,
    )
    groups: dict[str, list[Observation]] = {}
    for observation in valid:
        groups.setdefault(observation.output_digest, []).append(observation)
    winning_digest, winning = (None, [])
    if groups:
        winning_digest, winning = max(groups.items(), key=lambda item: (len(item[1]), item[0]))
    accepted = len(winning) >= quorum
    score = float(median([item.score for item in winning])) if winning else None
    score_agrees = bool(winning) and max(item.score for item in winning) - min(item.score for item in winning) <= score_tolerance
    if accepted and score_agrees:
        reason = "quorum"
    elif errors and not valid:
        reason = "invalid_observation"
    elif errors:
        reason = "binding_or_commitment_failure"
    else:
        reason = "insufficient_agreement"
    return {
        "accepted": bool(accepted and score_agrees),
        "valid_observations": len(valid),
        "agreeing_observations": len(winning),
        "quorum": quorum,
        "output_digest": winning_digest,
        "score": score,
        "provider_ids": [item.provider_id for item in winning],
        "invalid_commitments": invalid,
        "reason": reason,
        "errors": errors,
        "request_id": request_id,
        "request_digest": request_digest,
        "model_digest": model_digest,
    }


def _receipt_body(receipt: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in receipt.items() if key != "receipt_digest"}


def build_receipt(
    *,
    request_id: str,
    model_digest: str,
    input_payload: Any,
    observations: Iterable[Observation],
    request_digest: str | None = None,
    quorum: int = 2,
    score_tolerance: float = DEFAULT_SCORE_TOLERANCE,
) -> Receipt:
    request_id = _require_text(request_id, "request_id")
    model_digest = _require_text(model_digest, "model_digest")
    if request_digest is None:
        request_digest = digest_json(input_payload)
    request_digest = _require_text(request_digest, "request_digest")
    obs_list = list(observations)
    decision = quorum_verify(
        obs_list,
        quorum=quorum,
        score_tolerance=score_tolerance,
        request_id=request_id,
        request_digest=request_digest,
        model_digest=model_digest,
    )
    if decision["invalid_commitments"]:
        raise ValueError("cannot build receipt with invalid or out-of-context observations")
    if not decision["accepted"]:
        raise ValueError(f"cannot build receipt without an accepted quorum: {decision['reason']}")
    public_observations = [_public_observation(item) for item in obs_list]
    observation_digests = [digest_json(item) for item in public_observations]
    tree = MerkleTree(observation_digests)
    merkle_proofs = [
        {
            "provider_id": item["provider_id"],
            "leaf_digest": observation_digests[index],
            "proof": tree.proof_steps(index),
        }
        for index, item in enumerate(public_observations)
    ]
    body: dict[str, Any] = {
        "schema": RECEIPT_SCHEMA,
        "request_id": request_id,
        "request_digest": request_digest,
        "model_digest": model_digest,
        "input_digest": digest_json(input_payload),
        "output_digest": decision["output_digest"],
        "score": decision["score"],
        "providers": decision["provider_ids"],
        "quorum": quorum,
        "observations": public_observations,
        "observation_digests": observation_digests,
        "observations_root": tree.root,
        "observations_leaf_count": tree.leaf_count,
        "merkle_proofs": merkle_proofs,
        "redaction": "request payload and raw model outputs are excluded; only digests and public metadata remain",
    }
    receipt_digest = digest_json(body)
    return Receipt(
        schema=body["schema"],
        request_id=body["request_id"],
        request_digest=body["request_digest"],
        model_digest=body["model_digest"],
        input_digest=body["input_digest"],
        output_digest=body["output_digest"],
        score=body["score"],
        providers=tuple(body["providers"]),
        quorum=body["quorum"],
        observations=tuple(public_observations),
        observation_digests=tuple(observation_digests),
        observations_root=body["observations_root"],
        observations_leaf_count=body["observations_leaf_count"],
        merkle_proofs=tuple(merkle_proofs),
        redaction=body["redaction"],
        receipt_digest=receipt_digest,
    )


def verify_receipt(
    receipt: Mapping[str, Any] | Receipt,
    *,
    min_providers: int = 3,
    min_quorum: int = 2,
    score_tolerance: float = DEFAULT_SCORE_TOLERANCE,
) -> dict[str, Any]:
    """Verify a redacted receipt, its 2-of-3 decision, and every Merkle proof."""
    errors: list[str] = []
    score_tolerance = _validate_tolerance(score_tolerance)
    if isinstance(receipt, Receipt):
        receipt = receipt.to_dict()
    if not isinstance(receipt, Mapping):
        return {"valid": False, "errors": ["receipt must be a mapping"]}
    if receipt.get("schema") != RECEIPT_SCHEMA:
        errors.append("unsupported receipt schema")
    request_id = receipt.get("request_id")
    request_digest = receipt.get("request_digest")
    model_digest = receipt.get("model_digest")
    for field, value in (("request_id", request_id), ("request_digest", request_digest), ("model_digest", model_digest)):
        if not isinstance(value, str) or not value:
            errors.append(f"{field} is missing or invalid")
    observations = receipt.get("observations")
    observation_digests = receipt.get("observation_digests")
    proofs = receipt.get("merkle_proofs")
    if not isinstance(observations, list):
        errors.append("observations must be a list")
        observations = []
    if not isinstance(observation_digests, list):
        errors.append("observation_digests must be a list")
        observation_digests = []
    if not isinstance(proofs, list):
        errors.append("merkle_proofs must be a list")
        proofs = []
    leaf_count = receipt.get("observations_leaf_count")
    if not isinstance(leaf_count, int) or isinstance(leaf_count, bool) or leaf_count != len(observations):
        errors.append("observations_leaf_count does not match observations")
    if len(observations) < min_providers:
        errors.append(f"receipt must contain at least {min_providers} providers")
    if len(observations) != len(observation_digests):
        errors.append("observations and observation_digests length mismatch")
    if len(observations) != len(proofs):
        errors.append("observations and merkle_proofs length mismatch")

    expected_keys = {
        "provider_id", "request_id", "request_digest", "model_digest", "output_digest",
        "score", "commitment", "epoch", "nonce",
    }
    computed_digests: list[str] = []
    output_digests: list[str] = []
    provider_ids: list[str] = []
    for index, item in enumerate(observations):
        if not isinstance(item, Mapping):
            errors.append(f"observation {index} is invalid")
            computed_digests.append("")
            output_digests.append("")
            provider_ids.append(f"<observation-{index}>")
            continue
        if set(item) != expected_keys:
            errors.append(f"observation {index} has unexpected or missing fields")
        provider_id = item.get("provider_id")
        provider_ids.append(provider_id if isinstance(provider_id, str) else f"<observation-{index}>")
        if item.get("request_id") != request_id:
            errors.append(f"observation {index} request_id mismatch")
        if item.get("request_digest") != request_digest:
            errors.append(f"observation {index} request_digest mismatch")
        if item.get("model_digest") != model_digest:
            errors.append(f"observation {index} model_digest mismatch")
        try:
            validate_score(item.get("score"), name=f"observation {index} score")
            _require_epoch(item.get("epoch"))
            _require_text(provider_id, "provider_id")
            _require_text(item.get("nonce"), "nonce")
            _require_text(item.get("output_digest"), "output_digest")
            if not verify_commitment_digest(
                provider_id,
                item["output_digest"],
                item["nonce"],
                item.get("commitment"),
                request_digest=request_digest,
                model_digest=model_digest,
                epoch=item["epoch"],
            ):
                errors.append(f"observation {index} commitment mismatch")
        except (TypeError, ValueError):
            errors.append(f"observation {index} has invalid binding or score")
        if "revealed_output" in item or "output" in item or "metadata" in item:
            errors.append(f"observation {index} contains redaction-breaking plaintext fields")
        public = {key: item.get(key) for key in expected_keys}
        try:
            computed_digests.append(digest_json(public))
        except (TypeError, ValueError):
            computed_digests.append("")
            errors.append(f"observation {index} cannot be canonically serialized")
        output_digests.append(item.get("output_digest") if isinstance(item.get("output_digest"), str) else "")

    if len(provider_ids) != len(set(provider_ids)):
        errors.append("duplicate provider_id in observations")
    if observation_digests != computed_digests:
        errors.append("observation_digests do not match observations")
    try:
        tree = MerkleTree(computed_digests)
        expected_root = tree.root
    except ValueError:
        expected_root = ""
        errors.append("invalid observation digest in Merkle leaves")
    if receipt.get("observations_root") != expected_root:
        errors.append("observations_root mismatch")
    if isinstance(leaf_count, int) and leaf_count != len(computed_digests):
        errors.append("Merkle leaf count mismatch")

    if len(proofs) == len(observations):
        for index, proof_item in enumerate(proofs):
            if not isinstance(proof_item, Mapping):
                errors.append(f"proof {index} is invalid")
                continue
            if proof_item.get("provider_id") != provider_ids[index]:
                errors.append(f"proof {index} provider_id mismatch")
            if proof_item.get("leaf_digest") != computed_digests[index]:
                errors.append(f"proof {index} leaf digest mismatch")
            if not verify_merkle_steps(
                computed_digests[index], proof_item.get("proof", []), receipt.get("observations_root", "")
            ):
                errors.append(f"proof {index} does not verify")

    if len(output_digests) == len(observations) and output_digests:
        output_counts = Counter(output_digests)
        winning_digest, winning_count = max(output_counts.items(), key=lambda item: (item[1], item[0]))
        winning_indices = [index for index, value in enumerate(output_digests) if value == winning_digest]
        try:
            scores = [validate_score(observations[index].get("score")) for index in winning_indices]
        except (AttributeError, TypeError, ValueError):
            scores = []
        score_agrees = bool(scores) and max(scores) - min(scores) <= score_tolerance
        quorum_value = receipt.get("quorum")
        if not isinstance(quorum_value, int) or isinstance(quorum_value, bool) or quorum_value < min_quorum:
            errors.append("receipt quorum is below the offline verifier minimum")
            quorum_value = min_quorum
        if winning_count < quorum_value:
            errors.append("winning output does not reach quorum")
        if not score_agrees:
            errors.append("winning scores exceed tolerance")
        if receipt.get("output_digest") != winning_digest:
            errors.append("receipt output_digest mismatch")
        expected_score = float(median(scores)) if scores else None
        if receipt.get("score") != expected_score:
            errors.append("receipt score mismatch")
        expected_providers = [provider_ids[index] for index in winning_indices]
        if receipt.get("providers") != expected_providers:
            errors.append("receipt provider list mismatch")

    try:
        receipt_digest_ok = receipt.get("receipt_digest") == digest_json(_receipt_body(receipt))
    except (TypeError, ValueError):
        receipt_digest_ok = False
    if not receipt_digest_ok:
        errors.append("receipt_digest mismatch")
    return {
        "valid": not errors,
        "quorum_accepted": not any("quorum" in error or "winning" in error for error in errors),
        "consistent": len(set(output_digests)) == 1 if output_digests else False,
        "request_id": request_id,
        "checked_observations": len(observations),
        "observations_leaf_count": leaf_count,
        "observations_root": receipt.get("observations_root"),
        "receipt_digest": receipt.get("receipt_digest"),
        "errors": errors,
    }


def receipt_bytes(receipt: Receipt | Mapping[str, Any]) -> bytes:
    value = receipt.to_dict() if isinstance(receipt, Receipt) else dict(receipt)
    return canonical_bytes(value)
