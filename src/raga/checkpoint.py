"""
Checkpoint Manager for Multi-Agent Planning Graph.
Maintains state rollback history for recovery from non-correctable faults.
"""

from __future__ import annotations
from typing import List, Optional
from .graph import AgentGraph


class CheckpointManager:
    """
    Maintains a bounded rollback stack of verified graph states.
    """

    def __init__(self, max_checkpoints: int = 8) -> None:
        self.max_checkpoints = max_checkpoints
        self._snapshots: List[AgentGraph] = []

    def save_checkpoint(self, graph: AgentGraph) -> None:
        clone = graph.clone()
        self._snapshots.append(clone)
        if len(self._snapshots) > self.max_checkpoints:
            self._snapshots.pop(0)

    def rollback(self) -> Optional[AgentGraph]:
        if not self._snapshots:
            return None
        return self._snapshots.pop().clone()

    def peek(self) -> Optional[AgentGraph]:
        if not self._snapshots:
            return None
        return self._snapshots[-1]

    def has_checkpoints(self) -> bool:
        return len(self._snapshots) > 0

    def depth(self) -> int:
        return len(self._snapshots)

    def clear(self) -> None:
        self._snapshots.clear()
