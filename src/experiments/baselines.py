"""
Baseline Execution Strategies for Comparative Analysis (docs/evaluation_plan.md):
  1. Static Pipeline (Vanilla LangGraph): fixed graph, aborts on first persistent fault.
  2. Global Replanner (AOP-style): restarts entire pipeline from scratch upon failure (max 2 restarts).
  3. Majority-Voting Redundancy: runs 3 parallel copies of every node (high token cost).
  4. ResMAS (Heuristic Hardened Static): pre-hardens only highest-degree/highest-latency
     bottleneck node with a single static retry; no runtime structural surgery.
"""

from __future__ import annotations
from typing import Callable, Dict, List

from src.raga.graph import AgentGraph, AgentNode
from src.raga.telemetry import TelemetryProbe
from src.raga.runtime import ExecutionResult, NodeExecutionOutput

NodeRunnerFn = Callable[[AgentNode, AgentGraph, bool], NodeExecutionOutput]


def run_static_baseline(
    graph: AgentGraph,
    runner: NodeRunnerFn,
    probe: TelemetryProbe,
    task_id: str,
) -> ExecutionResult:
    g = graph.clone()
    order = g.execution_order()
    ideal_lat = sum(g.nodes[n].base_latency_s for n in order)
    res = ExecutionResult(task_id=task_id, completed=False, ideal_latency_s=ideal_lat)

    for nid in order:
        node = g.nodes[nid]
        out = runner(node, g, False)
        res.total_latency_s += out.latency_s
        res.total_tokens += out.tokens_used
        report = probe.evaluate(
            node_id=nid,
            latency_s=out.latency_s,
            output_data=out.output_data,
            expected_schema_keys=node.expected_schema_keys,
            tool_exceptions=out.tool_exceptions,
            total_tools_called=out.total_tools_called,
            semantic_score=out.semantic_score,
            context_tokens=out.context_tokens,
            crashed=out.crashed,
        )
        res.probe_overhead_s += report.probe_overhead_ms / 1000.0
        if not report.is_healthy:
            res.faults_encountered += 1
            res.failed_reason = f"Static abort at {nid}"
            return res

    res.completed = True
    return res


def run_global_replanner_baseline(
    graph: AgentGraph,
    runner: NodeRunnerFn,
    probe: TelemetryProbe,
    task_id: str,
    max_restarts: int = 2,
) -> ExecutionResult:
    """
    AOP-style global replanner: discards progress and restarts entire DAG on failure.
    """
    g = graph.clone()
    order = g.execution_order()
    ideal_lat = sum(g.nodes[n].base_latency_s for n in order)
    res = ExecutionResult(task_id=task_id, completed=False, ideal_latency_s=ideal_lat)

    for attempt in range(max_restarts + 1):
        attempt_ok = True
        attempt_start_lat = res.total_latency_s
        # Re-planning prompt overhead on restart
        if attempt > 0:
            replan_tok = 900
            replan_lat = 1.5
            res.total_tokens += replan_tok
            res.adaptation_tokens += replan_tok
            res.total_latency_s += replan_lat
            res.adaptation_overhead_s += replan_lat

        for nid in order:
            node = g.nodes[nid]
            out = runner(node, g, False)
            res.total_latency_s += out.latency_s
            res.total_tokens += out.tokens_used
            if attempt > 0:
                res.adaptation_tokens += out.tokens_used
            report = probe.evaluate(
                node_id=nid,
                latency_s=out.latency_s,
                output_data=out.output_data,
                expected_schema_keys=node.expected_schema_keys,
                tool_exceptions=out.tool_exceptions,
                total_tools_called=out.total_tools_called,
                semantic_score=out.semantic_score,
                context_tokens=out.context_tokens,
                crashed=out.crashed,
            )
            res.probe_overhead_s += report.probe_overhead_ms / 1000.0
            if not report.is_healthy:
                res.faults_encountered += 1
                if attempt > 0:
                    res.secondary_failures += 1
                attempt_ok = False
                break

        if attempt_ok:
            res.completed = True
            if attempt > 0:
                res.recovery_times_s.append(res.total_latency_s - attempt_start_lat)
            return res

    res.failed_reason = "Exhausted global replanning restarts"
    return res


def run_majority_vote_baseline(
    graph: AgentGraph,
    runner: NodeRunnerFn,
    probe: TelemetryProbe,
    task_id: str,
    replicas: int = 3,
) -> ExecutionResult:
    """
    Runs `replicas` parallel copies of every node and takes majority consensus
    (succeeds if >= ceil(replicas/2) copies are healthy). Extremely high token cost.
    """
    g = graph.clone()
    order = g.execution_order()
    ideal_lat = sum(g.nodes[n].base_latency_s for n in order)
    res = ExecutionResult(task_id=task_id, completed=False, ideal_latency_s=ideal_lat)
    quorum = (replicas // 2) + 1

    for nid in order:
        node = g.nodes[nid]
        healthy_count = 0
        max_lat = 0.0
        for r in range(replicas):
            out = runner(node, g, r > 0)
            max_lat = max(max_lat, out.latency_s)
            res.total_tokens += out.tokens_used
            if r > 0:
                res.adaptation_tokens += out.tokens_used
            report = probe.evaluate(
                node_id=f"{nid}_rep{r}",
                latency_s=out.latency_s,
                output_data=out.output_data,
                expected_schema_keys=node.expected_schema_keys,
                tool_exceptions=out.tool_exceptions,
                total_tools_called=out.total_tools_called,
                semantic_score=out.semantic_score,
                context_tokens=out.context_tokens,
                crashed=out.crashed,
            )
            res.probe_overhead_s += report.probe_overhead_ms / 1000.0
            if report.is_healthy:
                healthy_count += 1
            else:
                res.faults_encountered += 1

        res.total_latency_s += max_lat
        if healthy_count < quorum:
            res.failed_reason = f"Majority vote failed at {nid} ({healthy_count}/{replicas})"
            return res

    res.completed = True
    return res


def run_resmas_baseline(
    graph: AgentGraph,
    runner: NodeRunnerFn,
    probe: TelemetryProbe,
    task_id: str,
) -> ExecutionResult:
    """
    ResMAS heuristic hardened static topology: pre-provisions ONE static retry
    slot on the single highest-risk bottleneck node (max base_latency_s).
    Cannot adapt elsewhere in the graph at runtime.
    """
    g = graph.clone()
    order = g.execution_order()
    ideal_lat = sum(g.nodes[n].base_latency_s for n in order)
    res = ExecutionResult(task_id=task_id, completed=False, ideal_latency_s=ideal_lat)

    # Identify single bottleneck node statically
    bottleneck_id = max(order, key=lambda n: g.nodes[n].base_latency_s)

    for nid in order:
        node = g.nodes[nid]
        out = runner(node, g, False)
        res.total_latency_s += out.latency_s
        res.total_tokens += out.tokens_used
        report = probe.evaluate(
            node_id=nid,
            latency_s=out.latency_s,
            output_data=out.output_data,
            expected_schema_keys=node.expected_schema_keys,
            tool_exceptions=out.tool_exceptions,
            total_tools_called=out.total_tools_called,
            semantic_score=out.semantic_score,
            context_tokens=out.context_tokens,
            crashed=out.crashed,
        )
        res.probe_overhead_s += report.probe_overhead_ms / 1000.0
        if not report.is_healthy:
            res.faults_encountered += 1
            if nid == bottleneck_id:
                t_start = res.total_latency_s - out.latency_s
                # Static single backup retry at bottleneck
                out2 = runner(node, g, True)
                res.total_latency_s += out2.latency_s
                res.total_tokens += out2.tokens_used
                res.adaptation_tokens += out2.tokens_used
                r2 = probe.evaluate(
                    node_id=f"{nid}_static_bak",
                    latency_s=out2.latency_s,
                    output_data=out2.output_data,
                    expected_schema_keys=node.expected_schema_keys,
                    tool_exceptions=out2.tool_exceptions,
                    total_tools_called=out2.total_tools_called,
                    semantic_score=out2.semantic_score,
                    context_tokens=out2.context_tokens,
                    crashed=out2.crashed,
                )
                if r2.is_healthy:
                    res.adaptations_applied += 1
                    res.recovery_times_s.append(res.total_latency_s - t_start)
                    continue
                res.secondary_failures += 1
            res.failed_reason = f"ResMAS abort at {nid}"
            return res

    res.completed = True
    return res
