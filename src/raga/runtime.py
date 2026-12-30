"""
RAGA End-to-End Runtime Executor.
Executes a multi-agent DAG workflow step-by-step with live TelemetryProbe
monitoring, automatic AdaptationEngine surgery, checkpoint recovery,
and full metric instrumentation (TCR, MRT, AO, Tokens, GSS).
"""

from __future__ import annotations
import time
from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel, Field

from .graph import AgentGraph, AgentNode
from .telemetry import TelemetryProbe, HealthReport
from .adaptation_engine import AdaptationEngine, AdaptationType
from .checkpoint import CheckpointManager


class NodeExecutionOutput(BaseModel):
    output_data: Any = None
    latency_s: float = 1.0
    tokens_used: int = 500
    tool_exceptions: int = 0
    total_tools_called: int = 0
    semantic_score: float = 1.0
    context_tokens: int = 1000
    crashed: bool = False
    error_message: Optional[str] = None


NodeRunnerFn = Callable[[AgentNode, AgentGraph], NodeExecutionOutput]


class ExecutionResult(BaseModel):
    task_id: str
    completed: bool
    faults_encountered: int = 0
    adaptations_applied: int = 0
    adaptation_types: List[str] = Field(default_factory=list)
    total_latency_s: float = 0.0
    ideal_latency_s: float = 0.0
    recovery_times_s: List[float] = Field(default_factory=list)
    probe_overhead_s: float = 0.0
    adaptation_overhead_s: float = 0.0
    total_tokens: int = 0
    adaptation_tokens: int = 0
    secondary_failures: int = 0
    acyclic_preserved: bool = True
    failed_reason: Optional[str] = None


class RAGARuntime:
    """
    Closed-loop Runtime Adaptive Graph Executor.
    """

    def __init__(
        self,
        probe: Optional[TelemetryProbe] = None,
        engine: Optional[AdaptationEngine] = None,
        max_steps: int = 30,
    ) -> None:
        self.probe = probe or TelemetryProbe()
        self.chk_mgr = CheckpointManager()
        self.engine = engine or AdaptationEngine(checkpoint_mgr=self.chk_mgr)
        self.max_steps = max_steps

    def run(
        self,
        graph: AgentGraph,
        runner: NodeRunnerFn,
        backup_pool: Optional[Dict[str, List[AgentNode]]] = None,
        task_id: str = "task-0",
        ideal_latency_s: Optional[float] = None,
    ) -> ExecutionResult:
        self.engine.reset_history()
        self.engine.checkpoint_mgr.clear()

        backups: Dict[str, List[AgentNode]] = {
            role: [n.model_copy(deep=True) for n in nodes]
            for role, nodes in (backup_pool or {}).items()
        }

        graph = graph.clone()
        graph.state.task_id = task_id

        result = ExecutionResult(
            task_id=task_id,
            completed=False,
            ideal_latency_s=ideal_latency_s
            if ideal_latency_s is not None
            else sum(n.base_latency_s for n in graph.nodes.values()),
        )

        executed: set[str] = set()
        retries: Dict[str, int] = {}
        steps = 0
        pending_recovery_start: Optional[float] = None
        last_adapted: bool = False

        # Save initial clean checkpoint
        self.engine.checkpoint_mgr.save_checkpoint(graph)

        while steps < self.max_steps:
            order = graph.execution_order()
            next_nodes = [nid for nid in order if nid not in executed]
            if not next_nodes:
                result.completed = True
                break

            node_id = next_nodes[0]
            node = graph.nodes[node_id]
            steps += 1

            # Execute node
            out = runner(node, graph)
            result.total_latency_s += out.latency_s
            result.total_tokens += out.tokens_used
            if last_adapted:
                result.adaptation_tokens += out.tokens_used

            # Telemetry Probe
            report: HealthReport = self.probe.evaluate(
                node_id=node_id,
                latency_s=out.latency_s,
                output_data=out.output_data,
                expected_schema_keys=node.expected_schema_keys,
                tool_exceptions=out.tool_exceptions,
                total_tools_called=out.total_tools_called,
                semantic_score=out.semantic_score,
                context_tokens=out.context_tokens,
                crashed=out.crashed,
                explicit_error=out.error_message,
            )
            result.probe_overhead_s += report.probe_overhead_ms / 1000.0

            if report.is_healthy:
                executed.add(node_id)
                graph.state.completed_nodes.add(node_id)
                graph.state.total_tokens = result.total_tokens
                graph.state.total_latency_s = result.total_latency_s
                self.engine.checkpoint_mgr.save_checkpoint(graph)
                if pending_recovery_start is not None:
                    result.recovery_times_s.append(result.total_latency_s - pending_recovery_start)
                    pending_recovery_start = None
                last_adapted = False
            else:
                result.faults_encountered += 1
                if last_adapted:
                    result.secondary_failures += 1
                if pending_recovery_start is None:
                    pending_recovery_start = result.total_latency_s - out.latency_s

                t_adapt_start = time.perf_counter()
                r_count = retries.get(node_id, 0)
                new_graph, op = self.engine.select_and_apply(graph, report, backups, retry_count=r_count)
                adapt_wall_s = time.perf_counter() - t_adapt_start
                # Small realistic graph-surgery latency component recorded cleanly
                result.adaptation_overhead_s += adapt_wall_s

                if op is None:
                    result.completed = False
                    result.failed_reason = f"Unrecoverable fault at {node_id} ({report.fault_category.value})"
                    break

                graph = new_graph
                retries[node_id] = r_count + 1
                result.adaptations_applied += 1
                result.adaptation_types.append(op.value)
                last_adapted = True

                # If rollback happened, prune executed nodes not in restored completed set
                if op == AdaptationType.CHECKPOINT_ROLLBACK:
                    executed = set(graph.state.completed_nodes)

        if steps >= self.max_steps and not result.completed:
            result.failed_reason = "Max execution steps exceeded"

        result.acyclic_preserved = graph.is_acyclic()
        return result
