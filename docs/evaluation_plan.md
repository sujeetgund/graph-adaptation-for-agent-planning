# Evaluation Plan, Benchmarks & Dataset Information
## Runtime Graph Adaptation for Resilient Multi-Agent System Planning (RAGA)

This document formalizes the datasets, benchmark suites, failure injection protocols, evaluation metrics, and experimental matrices planned for the RAGA research paper.

---

## 1. Datasets & Benchmarks

To validate that RAGA generalizes across multi-step reasoning, web navigation, and tool usage, we select three standard benchmarks representing distinct MAS operational modalities:

### 1.1 GAIA (General AI Assistants Benchmark)
- **Source:** Mialon et al. (ICLR 2024 / HuggingFace)
- **Characteristics:** 466 complex multi-modal, multi-step real-world assistant questions requiring multi-tool orchestration (web browsing, code interpreters, calculator, document parsing).
- **Subsets:**
  - **Level 1 (Easy):** 1–3 reasoning steps, 1 tool.
  - **Level 2 (Moderate):** 4–8 reasoning steps, 2–4 tools (primary evaluation split).
  - **Level 3 (Hard):** 9+ steps, multi-modal synthesis, long-horizon planning.
- **Why GAIA for RAGA:** High risk of intermediate agent failure (hallucinated parameters, broken downloads, format divergence). Ideal for evaluating *Node Substitution* and *Subgraph Bypass*.

### 1.2 WebArena
- **Source:** Zhou et al. (ICLR 2024)
- **Characteristics:** Enterprise web environments (e-commerce, GitLab, Reddit forums, CMS). 812 web-based long-horizon planning tasks evaluated against real deterministic end-state validations.
- **Why WebArena for RAGA:** Web environments suffer from dynamic DOM alterations, timeout drops, and network delays. Directly tests *Edge Rerouting* (re-trying via alternative DOM parsing path) and *Checkpoint Rollback*.

### 1.3 AgentBench
- **Source:** Liu et al. (ICLR 2024)
- **Characteristics:** Multi-turn benchmark evaluating agents across 8 distinct environments: Operating System (bash), Database (SQL), Knowledge Graph, Digital Card Games, and Lateral Thinking.
- **Why AgentBench for RAGA:** Distinct OS and DB execution nodes allow simulating concrete agent crashes, sandbox exceptions, and syntax failures.

---

## 2. Controlled Fault Injection Protocol

To evaluate resilience objectively, we implement a synthetic **Fault Injection Shim** into the agent execution harness. Faults are injected with probability $P_{\text{fault}} \in \{0.0, 0.1, 0.2, 0.3, 0.5\}$.

| Fault Category | Simulated Mechanism | Trigger Event | Adaptation Target |
|---|---|---|---|
| **Crash / Timeout** | Artificial latency drop or connection abort | HTTP 504 / Task deadline exceeded | Node Substitution / Rollback |
| **Tool / Schema Violation** | Corrupted JSON arguments or missing mandatory parameters | Pydantic parse error | Node Substitution / Agent Swap |
| **Semantic Drift / Hallucination** | Incoherent or ungrounded plan steps | Verification probe score $< \tau$ | Subgraph Bypass / Re-routing |
| **Context Limit Exceeded** | Agent memory overflow | Token length $> K_{\max}$ | Context Pruning + Checkpoint Rollback |

---

## 3. Evaluation Metrics

### 3.1 Primary Performance Metrics
1. **Task Completion Rate (TCR):**
   $$\text{TCR} = \frac{N_{\text{success}}}{N_{\text{total}}} \times 100\%$$
   Evaluated with and without fault injection across static vs. adaptive graphs.

2. **Resilience Gain ($\Delta R$):**
   $$\Delta R = \text{TCR}_{\text{RAGA}} - \text{TCR}_{\text{Static Baseline}}$$
   Measures the net percentage improvement in completed tasks under identical failure regimes.

3. **Mean Recovery Time (MRT):**
   Average wall-clock time elapsed from fault detection probe triggering to resumption of valid plan execution.

### 3.2 Efficiency & Overhead Metrics
4. **Adaptation Overhead (AO):**
   $$\text{AO} = \frac{T_{\text{RAGA}} - T_{\text{Ideal}}}{T_{\text{Ideal}}} \times 100\%$$
   The execution time overhead introduced by telemetry probes and graph surgery operations.

5. **Token Cost Efficiency (TCE):**
   Ratio of incremental tokens spent on graph adaptation versus full replanning from scratch:
   $$\text{TCE} = \frac{\text{Tokens}_{\text{RAGA adaptation}}}{\text{Tokens}_{\text{Full Pipeline Restart}}}$$

6. **Graph Stability Score (GSS):**
   Proportion of adaptations that successfully led to task completion without triggering secondary cascading adaptations.

---

## 4. Baselines for Comparison

We compare RAGA against four baseline strategies:
1. **Static Pipeline (Vanilla LangGraph):** Fixed graph with default retry loops; aborts on persistent exception.
2. **Global Replanner (AOP-style):** Discards remaining plan on failure and triggers global re-decomposition from scratch.
3. **Majority-Voting Redundancy (Static Multi-Agent):** Runs 3 parallel copies of all agents throughout (high token cost baseline).
4. **ResMAS (Heuristic Topology):** Static topology chosen via offline resilience heuristics without runtime adaptation.

---

## 5. Experimental Test Matrix

| Benchmark | Tasks Evaluated | Fault Rates ($P_{\text{fault}}$) | Models Tested |
|---|---|---|---|
| **GAIA (L1 & L2)** | 100 tasks | 0%, 10%, 25%, 50% | GPT-4o-mini / Claude 3.5 Sonnet / Llama-3.1-70B |
| **WebArena** | 50 tasks | 0%, 15%, 30% | GPT-4o / Claude 3.5 Sonnet |
| **AgentBench (OS+DB)** | 100 tasks | 0%, 20%, 40% | GPT-4o-mini / DeepSeek-V2.5 |
