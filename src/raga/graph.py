"""
Formal Graph Data Structure for Multi-Agent Systems.
Formulation: G_t = (V_t, E_t, P_t, S_t)
"""

from __future__ import annotations
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field
import networkx as nx


class AgentRole(str, Enum):
    PLANNER = "planner"
    EXECUTOR = "executor"
    CRITIC = "critic"
    TOOL_CALLER = "tool_caller"
    SYNTHESIZER = "synthesizer"
    ARBITRATOR = "arbitrator"
    BACKUP = "backup"


class AgentNode(BaseModel):
    id: str
    role: AgentRole
    model_name: str = "gpt-4o-mini"
    prompt_template: str = ""
    assigned_tools: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    is_critical: bool = True
    expected_schema_keys: List[str] = Field(default_factory=list)
    token_cost_estimate: int = 500
    base_latency_s: float = 1.0

    def __hash__(self) -> int:
        return hash(self.id)


class AgentEdge(BaseModel):
    source_id: str
    target_id: str
    condition: Optional[str] = None  # Conditional routing guard
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def tuple(self) -> tuple[str, str]:
        return (self.source_id, self.target_id)


class ExecutionState(BaseModel):
    task_id: str
    global_scratchpad: Dict[str, Any] = Field(default_factory=dict)
    step_history: List[Dict[str, Any]] = Field(default_factory=list)
    completed_nodes: Set[str] = Field(default_factory=set)
    failed_nodes: Set[str] = Field(default_factory=set)
    iteration_count: int = 0
    total_tokens: int = 0
    total_latency_s: float = 0.0


class AgentGraph:
    """
    Mutable Multi-Agent Collaboration Graph: G_t = (V_t, E_t, P_t, S_t).
    Maintains graph invariants, cycle checks, and topological execution order.
    """

    def __init__(self, name: str = "RAGA-MAS-Graph") -> None:
        self.name = name
        self.nodes: Dict[str, AgentNode] = {}
        self.edges: List[AgentEdge] = []
        self.state: ExecutionState = ExecutionState(task_id="default-task")
        self._nx_graph: nx.DiGraph = nx.DiGraph()

    def add_node(self, node: AgentNode) -> None:
        self.nodes[node.id] = node
        self._nx_graph.add_node(node.id, role=node.role.value, model=node.model_name)

    def remove_node(self, node_id: str) -> None:
        if node_id in self.nodes:
            del self.nodes[node_id]
        if self._nx_graph.has_node(node_id):
            self._nx_graph.remove_node(node_id)
        self.edges = [e for e in self.edges if e.source_id != node_id and e.target_id != node_id]

    def has_edge(self, source_id: str, target_id: str) -> bool:
        return self._nx_graph.has_edge(source_id, target_id)

    def add_edge(self, source_id: str, target_id: str, condition: Optional[str] = None) -> None:
        if source_id not in self.nodes or target_id not in self.nodes:
            raise ValueError(f"Nodes {source_id} and {target_id} must exist before connecting.")
        if self._nx_graph.has_edge(source_id, target_id):
            return
        edge = AgentEdge(source_id=source_id, target_id=target_id, condition=condition)
        self.edges.append(edge)
        self._nx_graph.add_edge(source_id, target_id, condition=condition)

    def remove_edge(self, source_id: str, target_id: str) -> None:
        self.edges = [e for e in self.edges if not (e.source_id == source_id and e.target_id == target_id)]
        if self._nx_graph.has_edge(source_id, target_id):
            self._nx_graph.remove_edge(source_id, target_id)

    def is_acyclic(self) -> bool:
        return nx.is_directed_acyclic_graph(self._nx_graph)

    def would_create_cycle(self, source_id: str, target_id: str) -> bool:
        """Checks whether adding edge (source_id -> target_id) introduces a cycle."""
        if source_id == target_id:
            return True
        if not self._nx_graph.has_node(source_id) or not self._nx_graph.has_node(target_id):
            return False
        return nx.has_path(self._nx_graph, target_id, source_id)

    def get_successors(self, node_id: str) -> List[str]:
        if self._nx_graph.has_node(node_id):
            return list(self._nx_graph.successors(node_id))
        return []

    def get_predecessors(self, node_id: str) -> List[str]:
        if self._nx_graph.has_node(node_id):
            return list(self._nx_graph.predecessors(node_id))
        return []

    def active_nodes(self) -> List[str]:
        return [n_id for n_id, node in self.nodes.items() if node.is_active]

    def execution_order(self) -> List[str]:
        if self.is_acyclic():
            return [n_id for n_id in nx.topological_sort(self._nx_graph) if self.nodes[n_id].is_active]
        return self.active_nodes()

    def clone(self) -> AgentGraph:
        """Deep clone of graph for checkpointing."""
        new_g = AgentGraph(name=f"{self.name}-snapshot")
        for node in self.nodes.values():
            new_g.add_node(node.model_copy(deep=True))
        for edge in self.edges:
            new_g.add_edge(edge.source_id, edge.target_id, condition=edge.condition)
        new_g.state = self.state.model_copy(deep=True)
        return new_g

    def summary(self) -> Dict[str, Any]:
        return {
            "node_count": len(self.nodes),
            "active_node_count": len(self.active_nodes()),
            "edge_count": len(self.edges),
            "nodes": [f"{n.id} ({n.role.value})" for n in self.nodes.values() if n.is_active],
            "edges": [f"{e.source_id} -> {e.target_id}" for e in self.edges],
            "is_acyclic": self.is_acyclic(),
        }
