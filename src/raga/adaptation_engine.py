"""
RAGA Adaptation Engine: Executes formal graph edit operations.
Supports 5 atomic graph transformations:
1. Node Substitution
2. Edge Rerouting
3. Subgraph Bypass
4. Parallel Forking
5. Checkpoint Rollback
"""

from __future__ import annotations
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from .graph import AgentGraph, AgentNode, AgentRole
from .checkpoint import CheckpointManager


class AdaptationType(str, Enum):
    NODE_SUBSTITUTION = "node_substitution"
    EDGE_REROUTING = "edge_rerouting"
    SUBGRAPH_BYPASS = "subgraph_bypass"
    PARALLEL_FORK = "parallel_fork"
    CHECKPOINT_ROLLBACK = "checkpoint_rollback"


class AdaptationRecord(BaseModel):
    adaptation_type: AdaptationType
    target_node_id: str
    description: str
    details: Dict[str, str] = Field(default_factory=dict)
    success: bool = True


class AdaptationEngine:
    """
    Executes structural transformations on the AgentGraph upon fault trigger.
    """

    def __init__(self, checkpoint_mgr: Optional[CheckpointManager] = None) -> None:
        self.checkpoint_mgr = checkpoint_mgr or CheckpointManager()
        self.adaptation_history: List[AdaptationRecord] = []

    def substitute_node(
        self,
        graph: AgentGraph,
        failing_node_id: str,
        backup_node: AgentNode,
    ) -> AgentGraph:
        """
        Operation 1: Node Substitution
        Swaps failing node vf with a backup agent, maintaining incoming and outgoing edges.
        """
        if failing_node_id not in graph.nodes:
            raise KeyError(f"Target node {failing_node_id} does not exist in graph.")

        # Save checkpoint before surgery
        self.checkpoint_mgr.save_checkpoint(graph)

        preds = graph.get_predecessors(failing_node_id)
        succs = graph.get_successors(failing_node_id)

        # Decommission failing node
        graph.remove_node(failing_node_id)

        # Insert backup node
        graph.add_node(backup_node)

        # Re-attach topological edges
        for p in preds:
            graph.add_edge(p, backup_node.id)
        for s in succs:
            graph.add_edge(backup_node.id, s)

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.NODE_SUBSTITUTION,
            target_node_id=failing_node_id,
            description=f"Substituted failing agent {failing_node_id} with backup agent {backup_node.id} ({backup_node.model_name})",
            details={"replaced": failing_node_id, "substitute": backup_node.id},
        )
        self.adaptation_history.append(rec)
        return graph

    def reroute_edge(
        self,
        graph: AgentGraph,
        source_id: str,
        failing_intermediate_id: str,
        destination_id: str,
    ) -> AgentGraph:
        """
        Operation 2: Edge Rerouting
        Prunes failing node from path (source -> failing -> destination) and wires source -> destination directly.
        """
        self.checkpoint_mgr.save_checkpoint(graph)

        graph.remove_edge(source_id, failing_intermediate_id)
        graph.remove_edge(failing_intermediate_id, destination_id)
        graph.add_edge(source_id, destination_id)

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.EDGE_REROUTING,
            target_node_id=failing_intermediate_id,
            description=f"Rerouted path around {failing_intermediate_id}: wired {source_id} -> {destination_id} directly",
            details={"bypassed_node": failing_intermediate_id},
        )
        self.adaptation_history.append(rec)
        return graph

    def bypass_subgraph(
        self,
        graph: AgentGraph,
        subgraph_nodes: List[str],
        entry_node_id: str,
        exit_node_id: str,
    ) -> AgentGraph:
        """
        Operation 3: Subgraph Bypass
        Bypasses an entire faulty or stalled subgraph branch.
        """
        self.checkpoint_mgr.save_checkpoint(graph)

        for n_id in subgraph_nodes:
            if n_id in graph.nodes:
                graph.nodes[n_id].is_active = False
                graph.remove_node(n_id)

        graph.add_edge(entry_node_id, exit_node_id)

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.SUBGRAPH_BYPASS,
            target_node_id=",".join(subgraph_nodes),
            description=f"Bypassed faulty subgraph [{','.join(subgraph_nodes)}] directly connecting {entry_node_id} -> {exit_node_id}",
            details={"bypassed_nodes": str(subgraph_nodes)},
        )
        self.adaptation_history.append(rec)
        return graph

    def fork_parallel(
        self,
        graph: AgentGraph,
        source_id: str,
        target_id: str,
        parallel_nodes: List[AgentNode],
    ) -> AgentGraph:
        """
        Operation 4: Parallel Forking
        Injects redundant parallel candidate agents for high-risk reasoning steps.
        """
        self.checkpoint_mgr.save_checkpoint(graph)

        for p_node in parallel_nodes:
            graph.add_node(p_node)
            graph.add_edge(source_id, p_node.id)
            graph.add_edge(p_node.id, target_id)

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.PARALLEL_FORK,
            target_node_id=source_id,
            description=f"Spawned {len(parallel_nodes)} parallel candidate agents between {source_id} and {target_id}",
            details={"parallel_nodes": str([n.id for n in parallel_nodes])},
        )
        self.adaptation_history.append(rec)
        return graph

    def rollback_checkpoint(self, current_graph: AgentGraph) -> AgentGraph:
        """
        Operation 5: Checkpoint Rollback
        Reverts graph to the most recent stable snapshot.
        """
        restored = self.checkpoint_mgr.rollback()
        if restored is None:
            raise RuntimeError("No checkpoints available for rollback.")

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.CHECKPOINT_ROLLBACK,
            target_node_id="system",
            description="Reverted graph structure to last verified stable snapshot",
            details={"remaining_checkpoints": str(self.checkpoint_mgr.depth())},
        )
        self.adaptation_history.append(rec)
        return restored
