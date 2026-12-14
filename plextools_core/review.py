"""Explicit review decisions for exact, immutable operation proposals."""
from __future__ import annotations

from dataclasses import dataclass

from .planning import OperationProposal
from .collision import CollisionProposal


@dataclass(frozen=True)
class ReviewDecision:
    proposal_id: str
    approved: bool

    def __post_init__(self):
        if (not isinstance(self.proposal_id, str) or len(self.proposal_id) != 64
                or any(c not in "0123456789abcdef" for c in self.proposal_id)):
            raise ValueError("invalid proposal identifier")
        if type(self.approved) is not bool:
            raise ValueError("decision must be explicitly true or false")


def approved_proposals(proposals, decisions) -> tuple[OperationProposal | CollisionProposal, ...]:
    """Select exact approved proposals, rejecting stale or ambiguous decisions.

    Undecided and rejected proposals are excluded. This does not authorize
    filesystem writes: callers must separately revalidate and authorize them.
    """
    proposals = tuple(proposals)
    known = {}
    for proposal in proposals:
        if not isinstance(proposal, (OperationProposal, CollisionProposal)):
            raise TypeError("expected operation proposal")
        if proposal.proposal_id in known:
            raise ValueError("duplicate proposal")
        known[proposal.proposal_id] = proposal

    reviewed = {}
    for decision in decisions:
        if not isinstance(decision, ReviewDecision):
            raise TypeError("expected review decision")
        if decision.proposal_id not in known:
            raise ValueError("stale or unknown review decision")
        if decision.proposal_id in reviewed:
            raise ValueError("duplicate review decision")
        reviewed[decision.proposal_id] = decision.approved

    return tuple(p for p in proposals if reviewed.get(p.proposal_id, False))
