"""Execute only explicitly approved proposals after fresh validation.

The caller supplies domain-specific validation and execution. This module
never invents destinations or grants write authorization.
"""
from __future__ import annotations

from .review import approved_proposals
from .collision import CollisionProposal


def execute_reviewed(proposals, decisions, *, write=False, refresh, execute, audit):
    """Validate the entire approved selection before performing any mutation.

    Refresh must return the current proposal, or raise if it is unsafe.
    Recheck each item immediately before execution as well. Stop at the first
    failure; earlier successful operations are not automatically rolled back.
    """
    selected = approved_proposals(proposals, decisions)
    if write is not True:
        return selected

    def revalidate(proposal):
        current = refresh(proposal)
        if current != proposal:
            raise ValueError("approved proposal changed during revalidation")

    sources, targets = set(), set()
    for proposal in selected:
        for change in (proposal.changes if isinstance(proposal, CollisionProposal)
                       else proposal.companions + (proposal.primary,)):
            source, target = change.source, change.target
            if source in sources or target in targets:
                raise ValueError("overlapping approved operations")
            sources.add(source)
            targets.add(target)
    if sources & targets:
        raise ValueError("dependent approved operations are not supported")
    for proposal in selected:
        revalidate(proposal)
    for proposal in selected:
        revalidate(proposal)
        audit("INTENT", proposal)
        try:
            execute(proposal)
        except Exception:
            audit("ERROR", proposal)
            raise
        audit("COMPLETED", proposal)
    return selected
