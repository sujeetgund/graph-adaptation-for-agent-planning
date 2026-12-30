"""
Synthetic Benchmark Graph Topologies modeled on GAIA, WebArena, and AgentBench.
These DAGs faithfully represent the structural planning topologies (roles,
tool-calling dependencies, critical vs. non-critical enrichment subgraphs, and
backup pools) described in docs/evaluation_plan.md.

NOTE: These are controlled topology simulations used for Review 2 verification
of the RAGA runtime engine and adaptation policies prior to live LLM API runs
planned for Review 3.
"""

from __future__ import annotations
from typing import Dict, List, Tuple

from src.raga.graph import AgentGraph, AgentNode, AgentRole


def _make_backup_pool(roles: List[AgentRole], copies_per_role: int = 2) -> Dict[str, List[AgentNode]]:
    pool: Dict[str, List[AgentNode]] = {}
    for role in roles:
        pool[role.value] = [
            AgentNode(
                id=f"{role.value}_backup_{i}",
                role=role,
                model_name="claude-3-5-sonnet" if i == 1 else "gpt-4o",
                assigned_tools=["cached_tool", "fallback_api"],
                is_critical=True,
                expected_schema_keys=["data", "citations", "status"],
                token_cost_estimate=550,
                base_latency_s=1.1,
                metadata={"is_backup": True},
            )
            for i in range(1, copies_per_role + 1)
        ]
    return pool


def build_gaia_topology() -> Tuple[AgentGraph, Dict[str, List[AgentNode]]]:
    """
    GAIA-style multi-modal reasoning & tool orchestration DAG (6 nodes):
      Planner -> WebSearch -> DocumentParser -> FactVerifier (non-critical) -> CodeCalc -> Synthesizer
    """
    g = AgentGraph(name="GAIA-L2-Topology")
    nodes = [
        AgentNode(id="Planner", role=AgentRole.PLANNER, model_name="gpt-4o", is_critical=True,
                  expected_schema_keys=["plan", "steps"], token_cost_estimate=600, base_latency_s=1.2),
        AgentNode(id="WebSearch", role=AgentRole.TOOL_CALLER, model_name="gpt-4o-mini", is_critical=True,
                  assigned_tools=["web_search", "browser"], expected_schema_keys=["data", "citations", "status"],
                  token_cost_estimate=700, base_latency_s=1.6),
        AgentNode(id="DocumentParser", role=AgentRole.EXECUTOR, model_name="gpt-4o-mini", is_critical=True,
                  assigned_tools=["pdf_reader"], expected_schema_keys=["data", "citations", "status"],
                  token_cost_estimate=650, base_latency_s=1.3),
        AgentNode(id="FactVerifier", role=AgentRole.CRITIC, model_name="gpt-4o-mini", is_critical=False,
                  expected_schema_keys=["data", "status"], token_cost_estimate=480, base_latency_s=0.9),
        AgentNode(id="CodeCalc", role=AgentRole.TOOL_CALLER, model_name="gpt-4o-mini", is_critical=True,
                  assigned_tools=["python_repl"], expected_schema_keys=["data", "status"],
                  token_cost_estimate=520, base_latency_s=1.1),
        AgentNode(id="Synthesizer", role=AgentRole.SYNTHESIZER, model_name="gpt-4o", is_critical=True,
                  expected_schema_keys=["answer", "status"], token_cost_estimate=580, base_latency_s=1.0),
    ]
    for n in nodes:
        g.add_node(n)
    edges = [
        ("Planner", "WebSearch"),
        ("WebSearch", "DocumentParser"),
        ("DocumentParser", "FactVerifier"),
        ("FactVerifier", "CodeCalc"),
        ("CodeCalc", "Synthesizer"),
    ]
    for u, v in edges:
        g.add_edge(u, v)

    backups = _make_backup_pool(
        [AgentRole.PLANNER, AgentRole.TOOL_CALLER, AgentRole.EXECUTOR, AgentRole.CRITIC, AgentRole.SYNTHESIZER],
        copies_per_role=2,
    )
    return g, backups


def build_webarena_topology() -> Tuple[AgentGraph, Dict[str, List[AgentNode]]]:
    """
    WebArena-style enterprise web automation DAG (7 nodes with optional style/UX check):
      GoalDecomposer -> DOMObserver -> ActionPlanner -> BrowserExecutor -> StateChecker (non-critical)
                     -> ErrorCorrector (non-critical) -> FinalValidator
    """
    g = AgentGraph(name="WebArena-Topology")
    nodes = [
        AgentNode(id="GoalDecomposer", role=AgentRole.PLANNER, model_name="gpt-4o", is_critical=True,
                  expected_schema_keys=["plan", "target_url"], token_cost_estimate=580, base_latency_s=1.1),
        AgentNode(id="DOMObserver", role=AgentRole.TOOL_CALLER, model_name="gpt-4o-mini", is_critical=True,
                  assigned_tools=["dom_extract"], expected_schema_keys=["data", "selectors", "status"],
                  token_cost_estimate=750, base_latency_s=1.8),
        AgentNode(id="ActionPlanner", role=AgentRole.PLANNER, model_name="gpt-4o-mini", is_critical=True,
                  expected_schema_keys=["action", "status"], token_cost_estimate=540, base_latency_s=1.0),
        AgentNode(id="BrowserExecutor", role=AgentRole.EXECUTOR, model_name="gpt-4o-mini", is_critical=True,
                  assigned_tools=["click", "type", "navigate"], expected_schema_keys=["data", "status"],
                  token_cost_estimate=680, base_latency_s=1.7),
        AgentNode(id="StateChecker", role=AgentRole.CRITIC, model_name="gpt-4o-mini", is_critical=False,
                  expected_schema_keys=["data", "status"], token_cost_estimate=420, base_latency_s=0.8),
        AgentNode(id="AuditLogger", role=AgentRole.CRITIC, model_name="gpt-4o-mini", is_critical=False,
                  expected_schema_keys=["data", "status"], token_cost_estimate=390, base_latency_s=0.7),
        AgentNode(id="FinalValidator", role=AgentRole.SYNTHESIZER, model_name="gpt-4o", is_critical=True,
                  expected_schema_keys=["answer", "status"], token_cost_estimate=500, base_latency_s=0.9),
    ]
    for n in nodes:
        g.add_node(n)
    edges = [
        ("GoalDecomposer", "DOMObserver"),
        ("DOMObserver", "ActionPlanner"),
        ("ActionPlanner", "BrowserExecutor"),
        ("BrowserExecutor", "StateChecker"),
        ("StateChecker", "AuditLogger"),
        ("AuditLogger", "FinalValidator"),
    ]
    for u, v in edges:
        g.add_edge(u, v)

    backups = _make_backup_pool(
        [AgentRole.PLANNER, AgentRole.TOOL_CALLER, AgentRole.EXECUTOR, AgentRole.CRITIC, AgentRole.SYNTHESIZER],
        copies_per_role=2,
    )
    return g, backups


def build_agentbench_topology() -> Tuple[AgentGraph, Dict[str, List[AgentNode]]]:
    """
    AgentBench-style OS (bash) & DB (SQL) hybrid workflow DAG (5 nodes):
      TaskRouter -> ShellAgent -> SQLQueryAgent -> OutputCritic (non-critical) -> ResultFormatter
    """
    g = AgentGraph(name="AgentBench-OSDB-Topology")
    nodes = [
        AgentNode(id="TaskRouter", role=AgentRole.PLANNER, model_name="gpt-4o-mini", is_critical=True,
                  expected_schema_keys=["plan", "env"], token_cost_estimate=450, base_latency_s=0.8),
        AgentNode(id="ShellAgent", role=AgentRole.TOOL_CALLER, model_name="gpt-4o-mini", is_critical=True,
                  assigned_tools=["bash_exec"], expected_schema_keys=["data", "exit_code", "status"],
                  token_cost_estimate=620, base_latency_s=1.4),
        AgentNode(id="SQLQueryAgent", role=AgentRole.TOOL_CALLER, model_name="gpt-4o-mini", is_critical=True,
                  assigned_tools=["sql_exec"], expected_schema_keys=["data", "rows", "status"],
                  token_cost_estimate=600, base_latency_s=1.3),
        AgentNode(id="OutputCritic", role=AgentRole.CRITIC, model_name="gpt-4o-mini", is_critical=False,
                  expected_schema_keys=["data", "status"], token_cost_estimate=410, base_latency_s=0.7),
        AgentNode(id="ResultFormatter", role=AgentRole.SYNTHESIZER, model_name="gpt-4o-mini", is_critical=True,
                  expected_schema_keys=["answer", "status"], token_cost_estimate=430, base_latency_s=0.8),
    ]
    for n in nodes:
        g.add_node(n)
    edges = [
        ("TaskRouter", "ShellAgent"),
        ("ShellAgent", "SQLQueryAgent"),
        ("SQLQueryAgent", "OutputCritic"),
        ("OutputCritic", "ResultFormatter"),
    ]
    for u, v in edges:
        g.add_edge(u, v)

    backups = _make_backup_pool(
        [AgentRole.PLANNER, AgentRole.TOOL_CALLER, AgentRole.CRITIC, AgentRole.SYNTHESIZER],
        copies_per_role=2,
    )
    return g, backups


TOPOLOGIES = {
    "GAIA (L1/L2)": build_gaia_topology,
    "WebArena": build_webarena_topology,
    "AgentBench (OS+DB)": build_agentbench_topology,
}
