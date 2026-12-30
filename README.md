# Runtime Graph Adaptation for Resilient Multi-Agent System Planning

## Research Paper Project

**Author:** Priyanshu Parashar (`priyanshu.23mim10021@vitbhopal.ac.in`)  
**Supervisor:** Dr. Abhishek Kumar Shukla (`abhishekkumarshukla@vitbhopal.ac.in`)  
**Institution:** School of Computing Science, Engineering and Artificial Intelligence, VIT Bhopal University  
**Target Venue:** ICML / NeurIPS / AAMAS / IEEE Access / AAAI 2027

---

## 1. Project Overview

Multi-Agent Systems (MAS) powered by Large Language Models (LLMs) are rapidly becoming the standard for autonomous planning and long-horizon execution. However, state-of-the-art frameworks (e.g., LangGraph, AutoGen, GPTSwarm) employ **static or pre-configured interaction graphs**. In real-world environments, intermediate agent failures—such as tool timeout, schema validation crashes, and semantic hallucination—inevitably trigger catastrophic cascading failure of the entire planning workflow.

**RAGA (Runtime Adaptive Graph Architecture)** introduces autonomous, runtime structural adaptation of the agent collaboration graph $\mathcal{G} = (V, E, P, S)$. By integrating non-intrusive execution telemetry probes with a formal library of graph edit operations (substitution, rerouting, bypass, parallel fork, rollback), RAGA maintains continuous execution progress under bounded agent failures.

---

## 2. Project Directory Structure

```
graph-adaptation-for-agent-planning/
├── docs/
│   ├── problem_statement.md         # Problem formulation & 5 Research Objectives
│   ├── literature_survey.md         # Detailed survey of 10+ papers & gap analysis
│   ├── evaluation_plan.md           # Dataset details, metrics & fault injection model
│   └── methodology.md               # Mathematical formulation of graph operations
├── src/
│   ├── raga/                        # Core RAGA framework module
│   │   ├── graph.py                 # Formal graph structure G=(V,E,P,S)
│   │   ├── telemetry.py             # Non-intrusive probe layer (latency, validity, error)
│   │   ├── adaptation_engine.py     # Graph surgery & edit operations
│   │   └── checkpoint.py            # Checkpointing & rollback mechanism
│   └── experiments/                 # Evaluation harness on GAIA, WebArena, AgentBench
│       ├── fault_injector.py        # Controlled synthetic fault injection shim
│       └── run_benchmarks.py        # Benchmark driver & metric aggregator
├── paper/
│   ├── main.tex                     # LaTeX research paper draft
│   └── figures/                     # Architecture & result plots
└── README.md
```

---

## 3. Implementation & Review Milestones (Project Plan)

| Review Milestone | Scope & Deliverables | Target Timeline | Progress |
|---|---|---|:---:|
| **Review 1 (25%)** | Problem definition, Literature Survey (10+ papers), Research Gap, Formal Objectives, Evaluation Plan | Weeks 1 – 4 | **Complete (100%)** |
| **Review 2 (50%)** | Core RAGA implementation (`src/raga/`), end-to-end runtime, controlled fault-injection harness (`src/experiments/`), unit tests, figures & IEEE paper draft (`paper/main.tex`, `paper/RAGA_Review2_Draft.pdf`) | Weeks 5 – 9 | **Complete (100%)** |
| **Review 3 (75%)** | Live LLM API integration (LangGraph), real GAIA/WebArena/AgentBench subsets, end-to-end accuracy & significance tests | Weeks 10 – 14 | Planned |
| **Review 4 / Final (100%)** | Full paper manuscript (LaTeX), experimental analysis, artifact release, presentation & submission | Weeks 15 – 18 | Planned |

---

## 4. Benchmark Datasets & Environments

To ensure generalizability across multi-modal reasoning, tool usage, and web automation, RAGA is evaluated on three standard MAS benchmarks:

| Benchmark | Domain / Modality | Scale / Split | Failure Modes Tested |
|---|---|---|---|
| **GAIA** (ICLR 2024) | Multi-modal reasoning, web browsing, code execution | 466 real-world assistant tasks (Level 1 & Level 2 splits) | Hallucinated arguments, API rate limits, tool output mismatches |
| **WebArena** (ICLR 2024) | Enterprise web automation (GitLab, e-commerce, forums) | 812 multi-step dynamic tasks | DOM alterations, network timeouts, element selector drop |
| **AgentBench** (ICLR 2024) | OS bash environments & SQL databases | 100 OS + 100 DB tasks | Terminal shell crashes, SQL syntax exceptions, sandbox errors |

---

## 5. Controlled Fault Injection Protocols

A synthetic fault injector shim tests the system resilience across failure probabilities $P_{\text{fault}} \in \{0\%, 10\%, 25\%, 50\%\}$:
1. **Crash / Timeout:** Artificial execution delay exceeding safety SLA ($\tau > 15\text{s}$) or network connection drops.
2. **Schema & Argument Divergence:** Corrupted JSON parameters, invalid types, or missing mandatory keys.
3. **Semantic Drift & Hallucination:** Agent outputs failing verification probe threshold scores.
4. **Context Overflow:** Token budget exhaustion during deep multi-turn agent iterations.

---

## 6. Evaluation Metrics

1. **Task Completion Rate (TCR):** Percentage of total planning tasks executed to verified completion.
2. **Resilience Gain ($\Delta R$):** Difference in TCR between RAGA and static baseline: $\Delta R = \text{TCR}_{\text{RAGA}} - \text{TCR}_{\text{Static}}$.
3. **Mean Recovery Time (MRT):** Average elapsed wall-clock latency from fault occurrence to valid plan execution resumption.
4. **Adaptation Overhead (AO):** Latency and computational cost incurred by the telemetry monitoring and graph transformation operations.
5. **Token Cost Efficiency (TCE):** Ratio of tokens consumed during graph adaptation vs. restarting the entire workflow from scratch.
6. **Graph Stability Score (GSS):** Probability that an applied graph edit successfully completes without triggering secondary cascading failures.

---

## 7. Baselines for Comparative Analysis

- **Static Baseline (LangGraph Default):** Fixed workflow pipeline; terminates upon unhandled node exception.
- **Global Replanner (AOP / ReAct):** Triggers full task re-decomposition from scratch upon failure.
- **Redundant Consensus (Majority Voting):** Triplicate parallel agent execution at each node (high token overhead).
- **ResMAS (AAAI 2024 Topology):** Heuristically hardened static topology without live runtime restructuring.

---

## 8. Key References

- **LangGraph** (LangChain, 2024) — Stateful agent graphs with manual conditional edges.
- **GPTSwarm** (ICML 2024) — Language agents as optimizable computation graphs.
- **ResMAS** (AAAI 2024) — Resilience quantification of multi-agent topologies.
- **Fault-Tolerant MAPF** (AAAI 2023) — Deterministic graph switching rules under agent failures.
- **GAIA Benchmark** (ICLR 2024) — General AI Assistants evaluation benchmark.
- **WebArena** (ICLR 2024) — Realistic web environment benchmark for autonomous agents.
