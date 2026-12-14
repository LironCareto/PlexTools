"""Immutable operation proposals shared by CLI and future review clients.

A proposal describes exact paths, not permission to change them. Execution
requires separate authorization and fresh filesystem/catalogue validation.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PathChange:
    source: Path
    target: Path


@dataclass(frozen=True)
class OperationProposal:
    operation: str
    category: str
    library_id: int
    library_name: str
    title: str
    year: int | None
    primary: PathChange
    companions: tuple[PathChange, ...] = ()

    def __post_init__(self):
        if self.operation not in {"RENAME", "MOVE"}:
            raise ValueError("unsupported operation")
        if not isinstance(self.companions, tuple):
            raise TypeError("companions must be an immutable tuple")
        if self.operation == "RENAME" and self.companions:
            raise ValueError("folder rename must not list individual companions")
        changes = self.companions + (self.primary,)
        if any(not isinstance(change, PathChange) for change in changes):
            raise TypeError("expected exact path changes")
        if any(change.source == change.target for change in changes):
            raise ValueError("source and target must differ")
        for paths in ([change.source for change in changes], [change.target for change in changes]):
            if len(set(paths)) != len(paths):
                raise ValueError("duplicate paths within proposal")

    def payload(self):
        def pair(change):
            return {"source": str(change.source), "target": str(change.target)}
        return {
            "schema_version": 1,
            "operation": self.operation,
            "category": self.category,
            "library_id": self.library_id,
            "library_name": self.library_name,
            "title": self.title,
            "year": self.year,
            "primary": pair(self.primary),
            "companions": [pair(change) for change in self.companions],
        }

    @property
    def proposal_id(self):
        canonical = json.dumps(self.payload(), sort_keys=True, ensure_ascii=False,
                               separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()
