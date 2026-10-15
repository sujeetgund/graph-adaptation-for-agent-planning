"""
RAGA Runtime Demonstration Script.
Demonstrates autonomous fault detection & runtime graph adaptation in a 4-agent MAS pipeline.
Run with: uv run python demo_adaptation.py
"""

import sys

# Ensure UTF-8 output on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.raga.graph import AgentGraph, AgentNode, AgentRole
from src.raga.telemetry import TelemetryProbe
from src.raga.adaptation_engine import AdaptationEngine
from src.raga.checkpoint import CheckpointManager

console = Console(highlight=False)


def print_graph_status(graph: AgentGraph, title: str) -> None:
    table = Table(title=title, show_header=True, header_style="bold cyan")
    table.add_column("Node ID", style="bold yellow")
    table.add_column("Role", style="green")
    table.add_column("Model Engine", style="magenta")
    table.add_column("Direct Successors (Next Handoff)", style="white")

    for node_id in graph.execution_order():
        node = graph.nodes[node_id]
        successors = graph.get_successors(node_id)
        table.add_row(
            node.id,
            node.role.value,
            node.model_name,
            " -> ".join(successors) if successors else "[bold red]TERMINAL / GOAL[/bold red]",
        )

    console.print(table)
    console.print(f"[bold dim]Graph Invariants: Acyclic={graph.is_acyclic()} | Nodes={len(graph.nodes)} | Edges={len(graph.edges)}[/bold dim]\n")


def main() -> None:
    console.print(
        Panel.fit(
            "[bold white]RAGA: Runtime Adaptive Graph Architecture[/bold white]\n"
            "[dim]Demonstration of Autonomous Fault Detection & Runtime Structural Adaptation[/dim]",
            border_style="blue",
        )
    )

    # 1. Initialize Graph & Engine
    graph = AgentGraph(name="Enterprise-Market-Research-Pipeline")
    chk_mgr = CheckpointManager()
    engine = AdaptationEngine(checkpoint_mgr=chk_mgr)
    probe = TelemetryProbe(threshold=0.65, timeout_budget_s=5.0)

    # 2. Build initial 4-agent sequential workflow
    planner = AgentNode(id="TaskPlanner", role=AgentRole.PLANNER, model_name="gpt-4o")
    scraper = AgentNode(id="WebScraperAgent", role=AgentRole.TOOL_CALLER, model_name="gpt-4o-mini", assigned_tools=["web_search", "browser_dom"])
    analyzer = AgentNode(id="DataAnalyzer", role=AgentRole.CRITIC, model_name="claude-3-5-sonnet")
    synthesizer = AgentNode(id="ReportSynthesizer", role=AgentRole.SYNTHESIZER, model_name="gpt-4o-mini")

    for node in [planner, scraper, analyzer, synthesizer]:
        graph.add_node(node)

    graph.add_edge("TaskPlanner", "WebScraperAgent")
    graph.add_edge("WebScraperAgent", "DataAnalyzer")
    graph.add_edge("DataAnalyzer", "ReportSynthesizer")

    print_graph_status(graph, "Stage 1: Initial Graph Topology G_0")

    # 3. Simulate Node 1: TaskPlanner Execution (Success)
    console.print("[bold green][OK] Step 1:[/bold green] TaskPlanner generated 3-phase execution plan.")
    chk_mgr.save_checkpoint(graph)

    # 4. Simulate Node 2: WebScraperAgent Execution (FAULT INJECTED)
    console.print("\n[bold yellow][RUNNING] Step 2:[/bold yellow] WebScraperAgent querying external URLs...")
    # Simulated fault: took 8.5 seconds (budget 5.0), threw 2 tool exceptions, missing expected schema key 'citations'
    faulty_latency = 8.5
    faulty_output = {"data": "Partial scrape text..."}  # missing 'citations' and 'raw_html'
    report = probe.evaluate(
        node_id="WebScraperAgent",
        latency_s=faulty_latency,
        output_data=faulty_output,
        expected_schema_keys=["data", "citations", "raw_html"],
        tool_exceptions=2,
        total_tools_called=2,
    )

    console.print(
        Panel.fit(
            f"[bold red][ALERT] TELEMETRY PROBE FAILURE DETECTED[/bold red]\n"
            f"Node: [yellow]{report.node_id}[/yellow]\n"
            f"Health Score: [bold red]{report.health_score}[/bold red] (Threshold: {probe.threshold})\n"
            f"Schema Conformity: {report.schema_conformity} | Latency: {report.normalized_latency} (8.5s) | Tool Succ: {report.tool_success_rate}\n"
            f"Diagnostic: [red]{report.error_message}[/red]",
            border_style="red",
        )
    )

    # 5. Trigger Autonomous Adaptation: Node Substitution
    console.print("[bold cyan][ADAPT] Initiating Adaptation Engine: Operation 1 (Node Substitution)...[/bold cyan]")
    backup_scraper = AgentNode(
        id="ResilientScraper_Fallback",
        role=AgentRole.TOOL_CALLER,
        model_name="claude-3-5-sonnet",  # Swapped to alternate model with robust tool calling
        assigned_tools=["cached_search", "headless_browser"],
    )

    graph = engine.substitute_node(
        graph=graph,
        failing_node_id="WebScraperAgent",
        backup_node=backup_scraper,
    )

    print_graph_status(graph, "Stage 2: Adapted Graph Topology G_1 (Post-Substitution)")

    # 6. Verify Backup Node Execution
    recovery_report = probe.evaluate(
        node_id="ResilientScraper_Fallback",
        latency_s=1.2,
        output_data={"data": "Full market text", "citations": ["url1", "url2"], "raw_html": "<html>...</html>"},
        expected_schema_keys=["data", "citations", "raw_html"],
        tool_exceptions=0,
        total_tools_called=1,
    )
    console.print(f"[bold green][OK] Recovery Verified:[/bold green] ResilientScraper_Fallback health score = [green]{recovery_report.health_score}[/green]")

    # 7. Demonstrate Edge Rerouting (Optional bypass optimization)
    console.print("\n[bold cyan][ADAPT] Demonstrating Operation 2: Edge Rerouting (Fast-path bypass)...[/bold cyan]")
    engine.reroute_edge(
        graph=graph,
        source_id="ResilientScraper_Fallback",
        failing_intermediate_id="DataAnalyzer",
        destination_id="ReportSynthesizer",
    )
    print_graph_status(graph, "Stage 3: Fast-Path Rerouted Graph G_2")

    # Summary
    console.print(
        Panel.fit(
            f"[bold green]RAGA Verification Complete[/bold green]\n"
            f"- Adaptations logged: {len(engine.adaptation_history)}\n"
            f"- Checkpoint stack depth: {chk_mgr.depth()}\n"
            f"- Acyclic safety invariant guaranteed: {graph.is_acyclic()}",
            border_style="green",
        )
    )


if __name__ == "__main__":
    main()
