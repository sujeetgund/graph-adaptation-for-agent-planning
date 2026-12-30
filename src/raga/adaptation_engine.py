"""
RAGA Adaptation Engine: Executes formal graph edit operations with
cycle-detection invariants and bounded recovery guarantees.

Supports 5 atomic graph transformations:
1. Node Substitution (Op_sub)
2. Edge Rerouting (Op_reroute)
3. Subgraph Bypass (Op_bypass)
4. Parallel Forking (Op_fork)
5. Checkpoint Rollback (Op_rollback)
"""

from __future__ import annotations
from enum import Enum
import time
from typing import Dict, List, Optional, Set
from pydantic import BaseModel, Field

from .graph import AgentGraph, AgentNode, AgentRole
from .checkpoint import CheckpointManager
from .telemetry import FaultCategory, HealthReport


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
    latency_ms: float = 0.0
    acyclic_verified: bool = True
    success: bool = True


class AdaptationEngine:
    """
    Executes structural transformations on the AgentGraph upon fault trigger.
    Enforces DAG cycle-freedom invariants before committing mutations.
    """

    def __init__(
        self,
        checkpoint_mgr: Optional[CheckpointManager] = None,
        max_adaptations_per_task: int = 8,
        enabled_ops: Optional[Set[AdaptationType]] = None,
    ) -> None:
        self.checkpoint_mgr = checkpoint_mgr or CheckpointManager()
        self.max_adaptations_per_task = max_adaptations_per_task
        self.enabled_ops: Set[AdaptationType] = (
            set(enabled_ops) if enabled_ops is not None else set(AdaptationType)
        )
        self.adaptation_history: List[AdaptationRecord] = []

    def reset_history(self) -> None:
        self.adaptation_history.clear()

    def _verify_dag_or_revert(self, graph: AgentGraph, snapshot: AgentGraph) -> tuple[AgentGraph, bool]:
        if graph.is_acyclic():
            return graph, True
        return snapshot, False

    def substitute_node(
        self,
        graph: AgentGraph,
        failing_node_id: str,
        backup_node: AgentNode,
    ) -> AgentGraph:
        """
        Operation 1: Node Substitution — Op_sub(v_f, v_alt)
        Swaps failing node v_f with a backup agent, preserving incoming & outgoing edges.
        """
        t0 = time.perf_counter()
        if failing_node_id not in graph.nodes:
            raise KeyError(f"Target node {failing_node_id} does not exist in graph.")

        snapshot = graph.clone()
        self.checkpoint_mgr.save_checkpoint(graph)

        preds = graph.get_predecessors(failing_node_id)
        succs = graph.get_successors(failing_node_id)

        graph.remove_node(failing_node_id)
        graph.add_node(backup_node)

        for p in preds:
            if p in graph.nodes:
                graph.add_edge(p, backup_node.id)
        for s in succs:
            if s in graph.nodes:
                graph.add_edge(backup_node.id, s)

        graph, ok = self._verify_dag_or_revert(graph, snapshot)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.NODE_SUBSTITUTION,
            target_node_id=failing_node_id,
            description=f"Substituted failing agent {failing_node_id} with backup agent {backup_node.id} ({backup_node.model_name})",
            details={"replaced": failing_node_id, "substitute": backup_node.id},
            latency_ms=round(elapsed_ms, 4),
            acyclic_verified=ok,
            success=ok,
        )
        self.adaptation_history.append(rec)
        return graph

    def reroute_edge(
        self,
        graph: AgentGraph,
        source_id: str,
        failing_intermediate_id: str,
        destination_id: str,
        deactivate_bypassed: bool = True,
    ) -> AgentGraph:
        """
        Operation 2: Edge Rerouting — Op_reroute(u, v_f, w)
        Prunes failing node from path (u -> v_f -> w) and wires (u -> w) directly.
        Checks cycle invariant before committing.
        """
        t0 = time.perf_counter()
        snapshot = graph.clone()
        self.checkpoint_mgr.save_checkpoint(graph)

        graph.remove_edge(source_id, failing_intermediate_id)
        graph.remove_edge(failing_intermediate_id, destination_id)
        graph.add_edge(source_id, destination_id)

        if deactivate_bypassed and failing_intermediate_id in graph.nodes:
            # Deactivate if no remaining outgoing path links it into the workflow
            if not graph.get_successors(failing_intermediate_id):
                graph.nodes[failing_intermediate_id].is_active = False

        graph, ok = self._verify_dag_or_revert(graph, snapshot)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.EDGE_REROUTING,
            target_node_id=failing_intermediate_id,
            description=f"Rerouted path around {failing_intermediate_id}: wired {source_id} -> {destination_id} directly",
            details={"bypassed_node": failing_intermediate_id, "from": source_id, "to": destination_id},
            latency_ms=round(elapsed_ms, 4),
            acyclic_verified=ok,
            success=ok,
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
        Operation 3: Subgraph Bypass — Op_bypass(G_sub)
        Skips a non-critical faulty or stalled subgraph branch and reconnects entry -> exit.
        """
        t0 = time.perf_counter()
        snapshot = graph.clone()
        self.checkpoint_mgr.save_checkpoint(graph)

        removed = []
        for n_id in subgraph_nodes:
            if n_id in graph.nodes:
                graph.nodes[n_id].is_active = False
                graph.remove_node(n_id)
                removed.append(n_id)

        if entry_node_id in graph.nodes and exit_node_id in graph.nodes:
            if not graph.would_create_cycle(entry_node_id, exit_node_id):
                graph.add_edge(entry_node_id, exit_node_id)

        graph, ok = self._verify_dag_or_revert(graph, snapshot)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.SUBGRAPH_BYPASS,
            target_node_id=",".join(removed) if removed else "none",
            description=f"Bypassed faulty subgraph [{','.join(removed)}] directly connecting {entry_node_id} -> {exit_node_id}",
            details={"bypassed_nodes": str(removed)},
            latency_ms=round(elapsed_ms, 4),
            acyclic_verified=ok,
            success=ok,
        )
        self.adaptation_history.append(rec)
        return graph

    def fork_parallel(
        self,
        graph: AgentGraph,
        source_id: str,
        target_id: str,
        parallel_nodes: List[AgentNode],
        replace_node_id: Optional[str] = None,
    ) -> AgentGraph:
        """
        Operation 4: Parallel Forking — Op_fork(v_i, {v_{i,1}, v_{i,2}})
        Injects redundant parallel candidate agents for high-risk reasoning steps.
        """
        t0 = time.perf_counter()
        snapshot = graph.clone()
        self.checkpoint_mgr.save_checkpoint(graph)

        if replace_node_id and replace_node_id in graph.nodes:
            graph.remove_node(replace_node_id)

        for p_node in parallel_nodes:
            graph.add_node(p_node)
            if source_id in graph.nodes:
                graph.add_edge(source_id, p_node.id)
            if target_id in graph.nodes:
                graph.add_edge(p_node.id, target_id)

        graph, ok = self._verify_dag_or_revert(graph, snapshot)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        rec = AdaptationRecord(
            adaptation_type=AdaptationType.PARALLEL_FORK,
            target_node_id=replace_node_id or source_id,
            description=f"Spawned {len(parallel_nodes)} parallel candidate agents between {source_id} and {target_id}",
            details={"parallel_nodes": str([n.id for n in parallel_nodes])},
            latency_ms=round(elapsed_ms, 4),
            acyclic_verified=ok,
            success=ok,
        )
        self.adaptation_history.append(rec)
        return graph

    def rollback_checkpoint(self, current_graph: AgentGraph) -> AgentGraph:
        """
        Operation 5: Checkpoint Rollback — Op_rollback(S_k)
        Reverts graph to the most recent stable snapshot.
        """
        t0 = time.perf_counter()
        restored = self.checkpoint_mgr.rollback()
        if restored is None:
            raise RuntimeError("No checkpoints available for rollback.")

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        rec = AdaptationRecord(
            adaptation_type=AdaptationType.CHECKPOINT_ROLLBACK,
            target_node_id="system",
            description="Reverted graph structure and state to last verified stable snapshot",
            details={"remaining_checkpoints": str(self.checkpoint_mgr.depth())},
            latency_ms=round(elapsed_ms, 4),
            acyclic_verified=restored.is_acyclic(),
            success=True,
        )
        self.adaptation_history.append(rec)
        return restored

    def select_and_apply(
        self,
        graph: AgentGraph,
        report: HealthReport,
        backup_pool: Dict[str, List[AgentNode]],
        retry_count: int = 0,
    ) -> tuple[AgentGraph, Optional[AdaptationType]]:
        """
        Policy dispatcher mapping telemetry fault category & graph criticality
        to one of the 5 atomic graph edit operations.
        """
        if len(self.adaptation_history) >= self.max_adaptations_per_task:
            return graph, None

        node_id = report.node_id
        if node_id not in graph.nodes:
            return graph, None

        node = graph.nodes[node_id]
        preds = graph.get_predecessors(node_id)
        succs = graph.get_successors(node_id)
        backups = backup_pool.get(node.role.value, [])
        cat = report.fault_category

        # 1. Context overflow -> Checkpoint Rollback (with context pruning)
        if (
            cat == FaultCategory.CONTEXT_OVERFLOW
            and AdaptationType.CHECKPOINT_ROLLBACK in self.enabled_ops
            and self.checkpoint_mgr.has_checkpoints()
            and retry_count == 0
        ):
            restored = self.rollback_checkpoint(graph)
            return restored, AdaptationType.CHECKPOINT_ROLLBACK

        # 2. Non-critical enrichment node failing with semantic drift -> Subgraph Bypass
        if (
            not node.is_critical
            and cat == FaultCategory.SEMANTIC_DRIFT
            and preds
            and succs
            and AdaptationType.SUBGRAPH_BYPASS in self.enabled_ops
        ):
            graph = self.bypass_subgraph(graph, [node_id], preds[0], succs[0])
            return graph, AdaptationType.SUBGRAPH_BYPASS

        # 3. Tool failure / Schema violation / Crash -> Node Substitution if backup exists
        if (
            cat in (FaultCategory.TOOL_FAILURE, FaultCategory.SCHEMA_VIOLATION, FaultCategory.CRASH_TIMEOUT)
            and backups
            and AdaptationType.NODE_SUBSTITUTION in self.enabled_ops
        ):
            backup = backups.pop(0)
            graph = self.substitute_node(graph, node_id, backup)
            return graph, AdaptationType.NODE_SUBSTITUTION

        # 4. Semantic drift on a critical node with preds & succs -> Parallel Fork (2 candidates)
        if (
            cat == FaultCategory.SEMANTIC_DRIFT
            and node.is_critical
            and preds
            and succs
            and AdaptationType.PARALLEL_FORK in self.enabled_ops
        ):
            c1 = AgentNode(
                id=f"{node_id}_fork1",
                role=node.role,
                model_name="claude-3-5-sonnet",
                is_critical=True,
                expected_schema_keys=node.expected_schema_keys,
                token_cost_estimate=node.token_cost_estimate,
                base_latency_s=node.base_latency_s,
            )
            c2 = AgentNode(
                id=f"{node_id}_fork2",
                role=node.role,
                model_name="gpt-4o",
                is_critical=True,
                expected_schema_keys=node.expected_schema_keys,
                token_cost_estimate=node.token_cost_estimate,
                base_latency_s=node.base_latency_s,
            )
            graph = self.fork_parallel(graph, preds[0], succs[0], [c1, c2], replace_node_id=node_id)
            return graph, AdaptationType.PARALLEL_FORK

        # 5. Non-critical node with direct bridge -> Edge Rerouting
        if (
            not node.is_critical
            and preds
            and succs
            and AdaptationType.EDGE_REROUTING in self.enabled_ops
        ):
            graph = self.reroute_edge(graph, preds[0], node_id, succs[0])
            return graph, AdaptationType.EDGE_REROUTING

        # 6. Fallback substitutions for remaining ops
        if backups and AdaptationType.NODE_SUBSTITUTION in self.enabled_ops:
            backup = backups.pop(0)
            graph = self.substitute_node(graph, node_id, backup)
            return graph, AdaptationType.NODE_SUBSTITUTION

        if (
            AdaptationType.CHECKPOINT_ROLLBACK in self.enabled_ops
            and self.checkpoint_mgr.has_checkpoints()
            and retry_count < 2
        ):
            restored = self.rollback_checkpoint(graph)
            return restored, AdaptationType.CHECKPOINT_ROLLBACK

        if preds and succs and AdaptationType.EDGE_REROUTING in self.enabled_ops and not node.is_critical:
            graph = self.reroute_edge(graph, preds[0], node_id, succs[0])
            return graph, AdaptationType.EDGE_REROUTING

        return graph, None
