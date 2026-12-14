"""Immutable collision-group proposal, including quarantine and inventory."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from .planning import PathChange


@dataclass(frozen=True)
class CollisionProposal:
    canonical_json: str
    changes: tuple[PathChange, ...]

    @property
    def proposal_id(self):
        return hashlib.sha256(self.canonical_json.encode("utf-8")).hexdigest()

    def payload(self):
        return json.loads(self.canonical_json)
