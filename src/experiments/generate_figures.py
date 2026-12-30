"""
Generates publication-grade IEEE figures from results/benchmark_results.json
into paper/figures/ (both vector PDF and 300 DPI PNG).

Run with: uv run python -m src.experiments.generate_figures
"""

from __future__ import annotations
import json
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

# Clean IEEE-style publication aesthetics
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.labelsize": 9,
    "legend.fontsize": 7.8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
})

COLORS = {
    "RAGA": "#1B4F72",                # Deep navy (primary)
    "Majority Vote (3x)": "#2E86AB",  # Steel blue
    "Global Replanner": "#D97706",    # Amber
    "ResMAS (Heuristic)": "#7C3AED",  # Muted violet
    "Static": "#B91C1C",              # Crimson
}
MARKERS = {
    "RAGA": "o",
    "Majority Vote (3x)": "s",
    "Global Replanner": "^",
    "ResMAS (Heuristic)": "D",
    "Static": "x",
}
LINESTYLES = {
    "RAGA": "-",
    "Majority Vote (3x)": "--",
    "Global Replanner": "-.",
    "ResMAS (Heuristic)": ":",
    "Static": "--",
}

FIG_DIR = "paper/figures"


def save_fig(fig: plt.Figure, name: str) -> None:
    os.makedirs(FIG_DIR, exist_ok=True)
    fig.savefig(os.path.join(FIG_DIR, f"{name}.pdf"))
    fig.savefig(os.path.join(FIG_DIR, f"{name}.png"))
    plt.close(fig)


def fig1_architecture() -> None:
    """Clean vector closed-loop RAGA architecture diagram."""
    fig, ax = plt.subplots(figsize=(7.6, 3.35))
    ax.set_xlim(0, 10.6)
    ax.set_ylim(0, 4.55)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, title_color="#111827", lw=1.2, tfs=7.6, bfs=6.2):
        patch = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.05,rounding_size=0.12",
            facecolor=fc, edgecolor=ec, linewidth=lw,
        )
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h - 0.25, title, ha="center", va="center",
                fontsize=tfs, fontweight="bold", color=title_color)
        if body:
            ax.text(x + w / 2, y + (h - 0.40) / 2, body, ha="center", va="center",
                    fontsize=bfs, color="#374151", linespacing=1.42)

    def arrow(x1, y1, x2, y2, color="#374151", ls="-", lw=1.2, label="", ly=0.14):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle="-|>,head_length=5,head_width=3",
            color=color, linestyle=ls, linewidth=lw,
        )
        ax.add_patch(arr)
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + ly, label,
                    ha="center", va="center", fontsize=6.2, color=color, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.9))

    # Top container: Execution Graph G_t
    outer = FancyBboxPatch(
        (0.25, 2.55), 10.1, 1.65,
        boxstyle="round,pad=0.05,rounding_size=0.14",
        facecolor="#F8FAFC", edgecolor="#64748B", linewidth=1.0, linestyle="--",
    )
    ax.add_patch(outer)
    ax.text(5.3, 4.00, r"Active Agent Collaboration Graph  $\mathcal{G}_t = (V_t, E_t, P_t, S_t)$",
            ha="center", va="center", fontsize=8.4, fontweight="bold", color="#1E293B")

    # Nodes inside graph
    box(0.65, 2.86, 1.75, 0.85, "Planner", "GPT-4o\nDecompose", "#DBEAFE", "#2563EB")
    box(2.95, 2.86, 1.85, 0.85, r"Tool Caller $v_f$", "FAULTY\nTimeout / Schema", "#FEE2E2", "#DC2626", title_color="#991B1B", lw=1.5)
    box(5.35, 2.86, 1.95, 0.85, "Critic / Verifier", "Optional\nEnrichment", "#E0F2FE", "#0284C7")
    box(7.85, 2.86, 1.95, 0.85, "Synthesizer", "Final Output\nAnswer", "#DCFCE7", "#16A34A")

    arrow(2.40, 3.28, 2.95, 3.28)
    arrow(4.80, 3.28, 5.35, 3.28)
    arrow(7.30, 3.28, 7.85, 3.28)

    # Bottom row: Telemetry -> Adaptation Engine -> Safety Guard
    box(0.25, 0.48, 2.75, 1.42, "Telemetry Probe Layer",
        r"$\mathrm{Health}(v_i)=w_1\mathrm{Conf}$" "\n" r"$+w_2(1-\hat{L})+w_3\mathrm{ToolSucc}$" "\n" r"$2\sigma$ latency + fault class",
        "#FEF3C7", "#D97706", tfs=7.3, bfs=6.0)

    box(3.65, 0.48, 3.30, 1.42, "Adaptation Engine",
        "1. Node Substitution (Op_sub)\n"
        "2. Edge Rerouting (Op_reroute)\n"
        "3. Subgraph Bypass (Op_bypass)\n"
        "4. Parallel Fork (Op_fork)\n"
        "5. Checkpoint Rollback (Op_rb)",
        "#EDE9FE", "#7C3AED", tfs=7.3, bfs=5.9)

    box(7.60, 0.48, 2.75, 1.42, "Safety & Checkpoint Guard",
        "DAG Cycle-Detection Check\n"
        "Bounded-K Recovery Guard\n"
        "Snapshot Stack (Undo/Restore)\n"
        r"Commit $\mathcal{G}_{t+1}$ if Acyclic",
        "#DCFCE7", "#15803D", tfs=7.1, bfs=5.9)

    # Closed-loop arrows
    arrow(3.87, 2.86, 1.62, 1.92, color="#DC2626", ls="--", label=r"Health < $\tau$", ly=0.04)
    arrow(3.00, 1.19, 3.65, 1.19, color="#7C3AED", label="Trigger", ly=0.22)
    arrow(6.95, 1.19, 7.60, 1.19, color="#15803D", label="Candidate", ly=0.22)
    arrow(8.97, 1.90, 8.97, 2.86, color="#15803D", lw=1.4, label=r"Commit $\mathcal{G}_{t+1}$", ly=0.0)

    ax.text(5.3, 0.16, "Backup Agent Pool (Heterogeneous Models / Fallback Tools)",
            ha="center", va="center", fontsize=6.7, color="#4B5563", style="italic")

    save_fig(fig, "fig1_architecture")


def fig2_tcr_vs_fault_rate(data: dict) -> None:
    """3-panel plot of TCR (%) vs P_fault across GAIA, WebArena, AgentBench."""
    topos = list(data["main_results"].keys())
    fault_rates = data["metadata"]["fault_rates"]
    strategies = ["RAGA", "Majority Vote (3x)", "Global Replanner", "ResMAS (Heuristic)", "Static"]

    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.55), sharey=True)
    for ax, topo in zip(axes, topos):
        for strat in strategies:
            ys = [data["main_results"][topo][f"{p:.1f}"][strat]["tcr"] for p in fault_rates]
            ax.plot(
                [p * 100 for p in fault_rates], ys,
                label=strat,
                color=COLORS[strat],
                marker=MARKERS[strat],
                linestyle=LINESTYLES[strat],
                linewidth=1.7 if strat == "RAGA" else 1.2,
                markersize=4.5,
            )
        ax.set_title(topo)
        ax.set_xlabel("Fault Probability $P_{\\mathrm{fault}}$ (%)")
        ax.set_xticks([0, 10, 20, 30, 50])
        ax.set_ylim(-2, 105)
        ax.grid(axis="y", linestyle=":", alpha=0.5)

    axes[0].set_ylabel("Task Completion Rate (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.12), frameon=False)
    fig.tight_layout()
    save_fig(fig, "fig2_tcr_vs_fault_rate")


def fig3_cost_and_overhead(data: dict) -> None:
    """2-panel figure: (a) Token Cost vs Fault Rate, (b) Mean Recovery Time at P=0.2, 0.3, 0.5."""
    topos = list(data["main_results"].keys())
    fault_rates = data["metadata"]["fault_rates"]
    strategies = ["RAGA", "Majority Vote (3x)", "Global Replanner", "ResMAS (Heuristic)", "Static"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 2.65))

    # (a) Mean total tokens across topologies vs P_fault
    for strat in strategies:
        ys = [
            statistics.mean(data["main_results"][t][f"{p:.1f}"][strat]["mean_tokens"] for t in topos)
            for p in fault_rates
        ]
        ax1.plot(
            [p * 100 for p in fault_rates], ys,
            label=strat,
            color=COLORS[strat],
            marker=MARKERS[strat],
            linestyle=LINESTYLES[strat],
            linewidth=1.7 if strat == "RAGA" else 1.2,
            markersize=4.5,
        )
    ax1.set_title("(a) Mean Tokens per Task")
    ax1.set_xlabel("Fault Probability $P_{\\mathrm{fault}}$ (%)")
    ax1.set_ylabel("Tokens")
    ax1.set_xticks([0, 10, 20, 30, 50])
    ax1.grid(axis="y", linestyle=":", alpha=0.5)

    # (b) Mean Recovery Time (s) comparison (strategies that recover)
    rec_strats = ["RAGA", "ResMAS (Heuristic)", "Global Replanner"]
    p_labels = ["0.1", "0.2", "0.3", "0.5"]
    x = np.arange(len(p_labels))
    w = 0.25
    for idx, strat in enumerate(rec_strats):
        vals = [
            statistics.mean(data["main_results"][t][pk][strat]["mrt_s"] for t in topos)
            for pk in p_labels
        ]
        ax2.bar(x + (idx - 1) * w, vals, width=w, color=COLORS[strat], label=strat, alpha=0.92)
    ax2.set_title("(b) Mean Recovery Time (MRT)")
    ax2.set_xlabel("Fault Probability $P_{\\mathrm{fault}}$")
    ax2.set_ylabel("MRT (seconds)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{int(float(p)*100)}%" for p in p_labels])
    ax2.grid(axis="y", linestyle=":", alpha=0.5)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.12), frameon=False)
    fig.tight_layout(w_pad=2.4)
    save_fig(fig, "fig3_cost_and_overhead")


def fig4_ablation_and_ops(data: dict) -> None:
    """2-panel figure: (a) Ablation study on GAIA P=0.3, (b) Edit operation frequencies."""
    ab = data["ablation_gaia_p03"]
    labels = list(ab.keys())
    tcrs = [ab[k]["tcr"] for k in labels]

    short_labels = [
        "Full RAGA",
        "− Node Sub",
        "− Edge Reroute",
        "− Subgraph Bypass",
        "− Parallel Fork",
        "− Rollback",
    ]
    bar_colors = ["#1B4F72"] + ["#64748B"] * (len(labels) - 1)
    # Highlight largest drop
    min_idx = int(np.argmin(tcrs))
    bar_colors[min_idx] = "#B91C1C"

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 2.7))
    y_pos = np.arange(len(short_labels))[::-1]
    bars = ax1.barh(y_pos, tcrs, color=bar_colors, height=0.62)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(short_labels)
    ax1.set_xlabel("Task Completion Rate (%)")
    ax1.set_title("(a) Ablation Study (GAIA, $P_{\\mathrm{fault}}=0.3$)")
    ax1.set_xlim(0, 108)
    ax1.grid(axis="x", linestyle=":", alpha=0.5)
    for bar, v in zip(bars, tcrs):
        ax1.text(v + 1.2, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=7.5)

    # (b) Adaptation operation distribution
    ops = data["operation_frequencies"]
    op_map = {
        "node_substitution": "Node Sub",
        "checkpoint_rollback": "Rollback",
        "subgraph_bypass": "Subgraph Bypass",
        "parallel_fork": "Parallel Fork",
        "edge_rerouting": "Edge Reroute",
    }
    sorted_ops = sorted(ops.items(), key=lambda kv: kv[1], reverse=True)
    op_labels = [op_map.get(k, k) for k, _ in sorted_ops]
    op_vals = [v for _, v in sorted_ops]
    op_colors = ["#1B4F72", "#2E86AB", "#7C3AED", "#D97706", "#16A34A"][:len(op_vals)]
    bars2 = ax2.bar(op_labels, op_vals, color=op_colors, width=0.58)
    ax2.set_title("(b) Adaptation Operation Frequency")
    ax2.set_ylabel("Total Invocations")
    ax2.set_ylim(0, max(op_vals) * 1.18)
    ax2.tick_params(axis="x", rotation=20)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    for bar, v in zip(bars2, op_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + max(op_vals) * 0.02, str(v),
                 ha="center", va="bottom", fontsize=7.5)

    fig.tight_layout()
    save_fig(fig, "fig4_ablation_and_ops")


def fig5_threshold_sensitivity(data: dict) -> None:
    """Dual-axis plot of TCR and AO (%) across health threshold tau."""
    sens = data["sensitivity_webarena_p02"]
    taus = [float(k) for k in sorted(sens.keys(), key=float)]
    tcrs = [sens[f"{t:.2f}"]["tcr"] for t in taus]
    aos = [sens[f"{t:.2f}"]["ao_pct"] for t in taus]

    fig, ax1 = plt.subplots(figsize=(4.6, 2.55))
    c1, c2 = "#1B4F72", "#D97706"
    l1 = ax1.plot(taus, tcrs, color=c1, marker="o", linewidth=1.8, label="TCR (%)")
    ax1.set_xlabel(r"Health Threshold $\tau$")
    ax1.set_ylabel("Task Completion Rate (%)", color=c1)
    ax1.tick_params(axis="y", labelcolor=c1)
    ax1.set_ylim(0, 105)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)

    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    l2 = ax2.plot(taus, aos, color=c2, marker="s", linestyle="--", linewidth=1.6, label="AO (%)")
    ax2.set_ylabel("Adaptation Overhead (%)", color=c2)
    ax2.tick_params(axis="y", labelcolor=c2)

    # Mark default tau=0.65
    ax1.axvline(0.65, color="#6B7280", linestyle=":", linewidth=1.1)
    ax1.text(0.655, 18, r"Default $\tau=0.65$", fontsize=7, color="#374151")

    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="lower left", frameon=False)
    ax1.set_title(r"Sensitivity to Health Threshold $\tau$ (WebArena, $P_{\mathrm{fault}}=0.2$)")
    fig.tight_layout()
    save_fig(fig, "fig5_threshold_sensitivity")


def main() -> None:
    with open("results/benchmark_results.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    fig1_architecture()
    fig2_tcr_vs_fault_rate(data)
    fig3_cost_and_overhead(data)
    fig4_ablation_and_ops(data)
    fig5_threshold_sensitivity(data)
    print(f"Generated 5 publication figures (PDF + PNG) in {FIG_DIR}/")


if __name__ == "__main__":
    main()
