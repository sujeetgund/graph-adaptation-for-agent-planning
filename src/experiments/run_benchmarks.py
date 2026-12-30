"""
RAGA Experimental Benchmark Driver & Metric Aggregator.
Evaluates RAGA vs. 4 baselines across 3 benchmark topologies (GAIA, WebArena,
AgentBench) and 5 fault rates P_fault in {0.0, 0.1, 0.2, 0.3, 0.5}.
Also executes:
  - Ablation study removing each of the 5 atomic graph edit operations
  - Sensitivity sweep over TelemetryProbe health threshold tau in [0.40, 0.90]

Saves reproducible JSON & CSV artifacts to results/.
Run with: uv run python -m src.experiments.run_benchmarks
"""

from __future__ import annotations
import csv
import json
import os
import statistics
from typing import Any, Dict, List, Set

from rich.console import Console
from rich.table import Table

from src.raga.adaptation_engine import AdaptationEngine, AdaptationType
from src.raga.checkpoint import CheckpointManager
from src.raga.runtime import ExecutionResult, RAGARuntime
from src.raga.telemetry import TelemetryProbe
from src.experiments.fault_injector import FaultInjector
from src.experiments.tasks import TOPOLOGIES
from src.experiments.baselines import (
    run_static_baseline,
    run_global_replanner_baseline,
    run_majority_vote_baseline,
    run_resmas_baseline,
)

console = Console(highlight=False)

FAULT_RATES = [0.0, 0.1, 0.2, 0.3, 0.5]
TASKS_PER_CELL = 200
BASE_SEED = 20261230


def aggregate_metrics(results: List[ExecutionResult], avg_restart_tokens: float) -> Dict[str, Any]:
    n = len(results)
    tcr = 100.0 * sum(1 for r in results if r.completed) / n
    all_recoveries = [t for r in results for t in r.recovery_times_s]
    mrt = statistics.mean(all_recoveries) if all_recoveries else 0.0

    # Adaptation Overhead (AO %): (T_actual - T_ideal) / T_ideal * 100 on completed tasks
    completed = [r for r in results if r.completed]
    if completed:
        ao_vals = [100.0 * max(0.0, r.total_latency_s - r.ideal_latency_s) / r.ideal_latency_s for r in completed]
        ao = statistics.mean(ao_vals)
        mean_tokens = statistics.mean(r.total_tokens for r in completed)
        mean_adapt_tokens = statistics.mean(r.adaptation_tokens for r in completed)
    else:
        ao = 0.0
        mean_tokens = statistics.mean(r.total_tokens for r in results)
        mean_adapt_tokens = statistics.mean(r.adaptation_tokens for r in results)

    # Actual wall-clock graph-surgery + probe overhead (ms)
    mean_surgery_ms = statistics.mean((r.adaptation_overhead_s + r.probe_overhead_s) * 1000.0 for r in results)

    # Token Cost Efficiency (TCE): ratio of adaptation tokens vs full pipeline restart tokens
    tce = (mean_adapt_tokens / avg_restart_tokens) if avg_restart_tokens > 0 else 0.0

    # Graph Stability Score (GSS): fraction of adaptations that did not trigger secondary cascading failures
    total_adapt = sum(r.adaptations_applied for r in results)
    secondary = sum(r.secondary_failures for r in results)
    gss = (max(0, total_adapt - secondary) / total_adapt) if total_adapt > 0 else 1.0

    acyclic_rate = 100.0 * sum(1 for r in results if r.acyclic_preserved) / n

    return {
        "n": n,
        "tcr": round(tcr, 2),
        "mrt_s": round(mrt, 3),
        "ao_pct": round(ao, 2),
        "surgery_overhead_ms": round(mean_surgery_ms, 3),
        "mean_tokens": round(mean_tokens, 1),
        "mean_adapt_tokens": round(mean_adapt_tokens, 1),
        "tce": round(tce, 3),
        "gss": round(gss, 3),
        "total_adaptations": total_adapt,
        "acyclic_rate_pct": round(acyclic_rate, 2),
    }


def run_cell(
    topo_name: str,
    fault_rate: float,
    strategy: str,
    n_tasks: int = TASKS_PER_CELL,
    threshold: float = 0.65,
    enabled_ops: Set[AdaptationType] | None = None,
) -> tuple[List[ExecutionResult], Dict[str, int]]:
    topo_fn = TOPOLOGIES[topo_name]
    results: List[ExecutionResult] = []
    op_counts: Dict[str, int] = {}

    for i in range(n_tasks):
        seed = BASE_SEED + i * 31 + int(fault_rate * 1000) + hash(topo_name) % 997
        graph, backups = topo_fn()
        probe = TelemetryProbe(threshold=threshold, timeout_budget_s=10.0)
        injector = FaultInjector(fault_rate=fault_rate, seed=seed, timeout_budget_s=10.0)

        if strategy == "RAGA":
            chk = CheckpointManager()
            eng = AdaptationEngine(checkpoint_mgr=chk, enabled_ops=enabled_ops)
            rt = RAGARuntime(probe=probe, engine=eng)
            res = rt.run(
                graph=graph,
                runner=lambda node, g, inj=injector: inj.execute_node(
                    node, g, is_backup=bool(node.metadata.get("is_backup") or "fork" in node.id)
                ),
                backup_pool=backups,
                task_id=f"{topo_name}-{i}",
            )
            for op in res.adaptation_types:
                op_counts[op] = op_counts.get(op, 0) + 1
        elif strategy == "Static":
            res = run_static_baseline(graph, injector.execute_node, probe, f"{topo_name}-{i}")
        elif strategy == "Global Replanner":
            res = run_global_replanner_baseline(graph, injector.execute_node, probe, f"{topo_name}-{i}")
        elif strategy == "Majority Vote (3x)":
            res = run_majority_vote_baseline(graph, injector.execute_node, probe, f"{topo_name}-{i}")
        elif strategy == "ResMAS (Heuristic)":
            res = run_resmas_baseline(graph, injector.execute_node, probe, f"{topo_name}-{i}")
        else:
            raise ValueError(f"Unknown strategy: {strategy}")

        results.append(res)

    return results, op_counts


def main() -> None:
    os.makedirs("results", exist_ok=True)
    strategies = ["Static", "ResMAS (Heuristic)", "Global Replanner", "Majority Vote (3x)", "RAGA"]

    console.print("[bold cyan]Running RAGA Review 2 Controlled Synthetic Benchmark Suite...[/bold cyan]")
    console.print(f"Topologies: {list(TOPOLOGIES.keys())} | Fault rates: {FAULT_RATES} | Tasks/cell: {TASKS_PER_CELL}\n")

    main_results: Dict[str, Any] = {}
    csv_rows: List[Dict[str, Any]] = []
    op_freq_total: Dict[str, int] = {}

    for topo_name in TOPOLOGIES:
        main_results[topo_name] = {}
        # Compute avg single-pipeline ideal restart tokens for TCE denominator
        sample_g, _ = TOPOLOGIES[topo_name]()
        restart_tokens = sum(n.token_cost_estimate for n in sample_g.nodes.values())

        for p_fault in FAULT_RATES:
            p_key = f"{p_fault:.1f}"
            main_results[topo_name][p_key] = {}
            static_tcr = 0.0

            for strat in strategies:
                raw, op_counts = run_cell(topo_name, p_fault, strat)
                metrics = aggregate_metrics(raw, avg_restart_tokens=restart_tokens)
                if strat == "Static":
                    static_tcr = metrics["tcr"]
                metrics["delta_r"] = round(metrics["tcr"] - static_tcr, 2)
                main_results[topo_name][p_key][strat] = metrics

                if strat == "RAGA":
                    for k, v in op_counts.items():
                        op_freq_total[k] = op_freq_total.get(k, 0) + v

                csv_rows.append({
                    "topology": topo_name,
                    "fault_rate": p_fault,
                    "strategy": strat,
                    **metrics,
                })

    # Print summary table at P_fault = 0.2 and 0.3
    for p_show in [0.2, 0.3, 0.5]:
        t = Table(title=f"Benchmark Summary at P_fault = {p_show:.1f} (Mean across 3 Topologies)", header_style="bold cyan")
        t.add_column("Strategy", style="bold")
        t.add_column("TCR (%)", justify="right")
        t.add_column("ΔR (%)", justify="right")
        t.add_column("MRT (s)", justify="right")
        t.add_column("AO (%)", justify="right")
        t.add_column("Mean Tokens", justify="right")
        t.add_column("TCE", justify="right")
        t.add_column("GSS", justify="right")

        for strat in strategies:
            ms = [main_results[tn][f"{p_show:.1f}"][strat] for tn in TOPOLOGIES]
            t.add_row(
                strat,
                f"{statistics.mean(m['tcr'] for m in ms):.2f}",
                f"{statistics.mean(m['delta_r'] for m in ms):+.2f}",
                f"{statistics.mean(m['mrt_s'] for m in ms):.2f}",
                f"{statistics.mean(m['ao_pct'] for m in ms):.2f}",
                f"{statistics.mean(m['mean_tokens'] for m in ms):.0f}",
                f"{statistics.mean(m['tce'] for m in ms):.3f}",
                f"{statistics.mean(m['gss'] for m in ms):.3f}",
            )
        console.print(t)

    # Ablation Study on GAIA (L1/L2) at P_fault = 0.3
    console.print("\n[bold cyan]Running Ablation Study (GAIA Topology, P_fault = 0.3)...[/bold cyan]")
    ablation_configs = {
        "Full RAGA (All 5 Ops)": set(AdaptationType),
        "w/o Node Substitution": set(AdaptationType) - {AdaptationType.NODE_SUBSTITUTION},
        "w/o Edge Rerouting": set(AdaptationType) - {AdaptationType.EDGE_REROUTING},
        "w/o Subgraph Bypass": set(AdaptationType) - {AdaptationType.SUBGRAPH_BYPASS},
        "w/o Parallel Fork": set(AdaptationType) - {AdaptationType.PARALLEL_FORK},
        "w/o Checkpoint Rollback": set(AdaptationType) - {AdaptationType.CHECKPOINT_ROLLBACK},
    }
    ablation_results: Dict[str, Any] = {}
    sample_g, _ = TOPOLOGIES["GAIA (L1/L2)"]()
    restart_tokens = sum(n.token_cost_estimate for n in sample_g.nodes.values())
    for label, ops in ablation_configs.items():
        raw, _ = run_cell("GAIA (L1/L2)", 0.3, "RAGA", n_tasks=300, enabled_ops=ops)
        ablation_results[label] = aggregate_metrics(raw, avg_restart_tokens=restart_tokens)

    # Threshold Sensitivity Sweep on WebArena at P_fault = 0.2
    console.print("[bold cyan]Running Health Threshold Sensitivity Sweep (WebArena, P_fault = 0.2)...[/bold cyan]")
    thresholds = [0.40, 0.50, 0.60, 0.65, 0.70, 0.80, 0.90]
    sensitivity_results: Dict[str, Any] = {}
    sample_g, _ = TOPOLOGIES["WebArena"]()
    restart_tokens_wa = sum(n.token_cost_estimate for n in sample_g.nodes.values())
    for tau in thresholds:
        raw, _ = run_cell("WebArena", 0.2, "RAGA", n_tasks=200, threshold=tau)
        sensitivity_results[f"{tau:.2f}"] = aggregate_metrics(raw, avg_restart_tokens=restart_tokens_wa)

    payload = {
        "metadata": {
            "mode": "controlled_synthetic_topology_simulation",
            "tasks_per_cell": TASKS_PER_CELL,
            "fault_rates": FAULT_RATES,
            "seed": BASE_SEED,
        },
        "main_results": main_results,
        "ablation_gaia_p03": ablation_results,
        "sensitivity_webarena_p02": sensitivity_results,
        "operation_frequencies": op_freq_total,
    }

    with open("results/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    with open("results/benchmark_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    console.print("\n[bold green]Saved results/benchmark_results.json and results/benchmark_results.csv[/bold green]")


if __name__ == "__main__":
    main()
