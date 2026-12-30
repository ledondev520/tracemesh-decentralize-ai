"""Dependency-free binary Merkle tree with deterministic inclusion proofs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from .canonical import sha256_hex


_LEAF_PREFIX = b"tracemesh-leaf-v2\x00"
_NODE_PREFIX = b"tracemesh-node-v2\x00"


def _validate_digest(value: str, *, name: str = "digest") -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError(f"{name} must be a 64-character SHA-256 hex digest")
    try:
        int(value, 16)
    except ValueError as exc:
        raise ValueError(f"{name} must be hexadecimal") from exc
    return value.lower()


def _leaf_hash(value: str) -> str:
    return sha256_hex(_LEAF_PREFIX + value.encode("ascii"))


def _node_hash(left: str, right: str) -> str:
    return sha256_hex(_NODE_PREFIX + bytes.fromhex(left) + bytes.fromhex(right))


@dataclass(frozen=True)
class MerkleProof:
    index: int
    siblings: tuple[str, ...]
    leaf: str
    root: str


class MerkleTree:
    """Deterministic tree with duplicated-last-node padding.

    The receipt stores ``leaf_count`` beside the root. This closes the common
    odd-leaf ambiguity where ``[a, b, c]`` and ``[a, b, c, c]`` otherwise share
    a root. Proof verification also requires the caller to check that count.
    """

    def __init__(self, leaves: Iterable[str]):
        self.leaves = tuple(_validate_digest(leaf, name="leaf") for leaf in leaves)
        if not self.leaves:
            raise ValueError("MerkleTree needs at least one leaf")
        self._levels = [tuple(_leaf_hash(value) for value in self.leaves)]
        while len(self._levels[-1]) > 1:
            level = self._levels[-1]
            next_level = []
            for index in range(0, len(level), 2):
                right = level[index + 1] if index + 1 < len(level) else level[index]
                next_level.append(_node_hash(level[index], right))
            self._levels.append(tuple(next_level))

    @property
    def root(self) -> str:
        return self._levels[-1][0]

    @property
    def leaf_count(self) -> int:
        return len(self.leaves)

    def proof(self, index: int) -> MerkleProof:
        if index < 0 or index >= len(self.leaves):
            raise IndexError(index)
        siblings: list[str] = []
        cursor = index
        for level in self._levels[:-1]:
            pair = cursor ^ 1
            siblings.append(level[pair] if pair < len(level) else level[cursor])
            cursor //= 2
        return MerkleProof(index, tuple(siblings), self.leaves[index], self.root)

    def proof_steps(self, index: int) -> list[dict[str, str]]:
        """Return JSON-safe sibling steps with explicit left/right order."""
        proof = self.proof(index)
        cursor = index
        steps: list[dict[str, str]] = []
        for sibling in proof.siblings:
            steps.append({"side": "left" if cursor % 2 else "right", "sibling": sibling})
            cursor //= 2
        return steps

    @staticmethod
    def verify(proof: MerkleProof) -> bool:
        try:
            current = _leaf_hash(_validate_digest(proof.leaf, name="leaf"))
            cursor = proof.index
            for sibling in proof.siblings:
                sibling = _validate_digest(sibling, name="sibling")
                current = _node_hash(current, sibling) if cursor % 2 == 0 else _node_hash(sibling, current)
                cursor //= 2
            return current == _validate_digest(proof.root, name="root")
        except (AttributeError, TypeError, ValueError):
            return False


def verify_merkle_steps(leaf: str, proof: Iterable[Mapping[str, str]], root: str) -> bool:
    """Verify JSON-safe proof steps against a root."""
    try:
        current = _leaf_hash(_validate_digest(leaf, name="leaf"))
        for step in proof:
            if not isinstance(step, Mapping):
                return False
            side = step.get("side")
            sibling = _validate_digest(step.get("sibling", ""), name="sibling")
            if side == "left":
                current = _node_hash(sibling, current)
            elif side == "right":
                current = _node_hash(current, sibling)
            else:
                return False
        return current == _validate_digest(root, name="root")
    except (TypeError, ValueError):
        return False
