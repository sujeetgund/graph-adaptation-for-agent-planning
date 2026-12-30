# Literature Survey
## Runtime Graph Adaptation for Resilient Multi-Agent System Planning

**Author:** Priyanshu Parashar (`priyanshu.23mim10021@vitbhopal.ac.in`)  
**Date:** October 2026  
**Review Stage:** Review 1 (25% Progress)

---

## 1. Introduction to the Research Area

Multi-agent systems (MAS) are increasingly used for complex, long-horizon planning tasks in domains such as autonomous robotics, enterprise automation, and LLM-based AI pipelines. Traditional MAS architectures rely on static, pre-defined communication graphs and execution topologies. However, real-world deployments reveal a fundamental brittleness: when a single agent node fails, hallucinates, or encounters an unexpected environment state, the entire pipeline collapses.

**Runtime Graph Adaptation** addresses this by allowing the agent collaboration graph $\mathcal{G} = (V, E, P)$ to dynamically reconfigure itself — adding, removing, or rerouting nodes and edges — during execution, without restarting from scratch.

---

## 2. Key Related Works

### 2.1 Graph-Based Multi-Agent Frameworks

| Paper / Framework | Year | Key Contribution | Limitation |
|---|---|---|---|
| **LangGraph** (LangChain) | 2024 | Stateful, cyclic agent graphs with runtime `Command`-based routing | Manual graph design; no automatic fault-triggered adaptation |
| **GPTSwarm** | 2024 | Treats agent collaboration as an optimizable computation graph | Optimization is offline/static, not runtime reactive |
| **Graph-of-Agents (GoA)** | 2024 | Hierarchical agent graphs for complex task decomposition | Static hierarchy, lacks structural fault recovery |
| **ResMAS** | 2024 | Studies topology impact on MAS resilience under agent errors | Simulated analysis only; no live structural healing |
| **AutoGen** (Microsoft) | 2023 | Conversation-driven multi-agent coordination | Lacks formal execution graph representation |

### 2.2 Resilient Planning & Fault Tolerance

| Paper | Year | Key Contribution | Limitation |
|---|---|---|---|
| **Okumura & Tixeuil — Fault-Tolerant MAPF** | 2023 | Deterministic switching rules for graph path planning when agents crash | Robotics-focused; cannot handle semantic/LLM agent failure modes |
| **Agent-Oriented Planning (AOP)** | 2024 | Decouples planner from executor; triggers localized re-planning on failure | Re-planning is token/time expensive; lacks structural graph edits |
| **MARL with Attention Fault Masking** | 2024 | Masks faulty agents dynamically via attention re-weighting | Requires policy retraining; not zero-shot for LLM agents |
| **Durable Execution & Checkpointing** | 2024 | Saves graph state snapshots for rollback on failure | High latency overhead; lacks granular subgraph surgery |

### 2.3 Graph-Augmented LLM Agents

| Paper | Year | Key Contribution |
|---|---|---|
| **GraphRAG** (Microsoft) | 2024 | Community-level graph structures for knowledge retrieval by agents |
| **SkillGraph / GraSP** | 2024 | Dynamic query and expansion of agent skill graphs |
| **GLA (Graph-Augmented LLM Agents)** | 2024 | Combines external graph memory with inner agent reasoning loops |

---

## 3. Research Gap Identification

Despite significant progress across graph-based MAS and resilience paradigms, a critical void remains:

> **No existing framework provides a unified, formal mechanism for *runtime* structural adaptation of the agent collaboration graph — driven by live execution telemetry — that simultaneously ensures task completeness, fault isolation, and rollback safety.**

Specifically:
- **GPTSwarm** optimizes topology offline before execution; it cannot recover when an agent crashes during execution.
- **LangGraph** provides branching primitives, but graph mutations must be hardcoded by humans rather than triggered autonomously via telemetry.
- **MAPF fault-tolerant planning** operates on geometric grid environments and fails to address semantic drift, tool-call formatting exceptions, and agent hallucinations.
- **ResMAS** empirically quantifies error propagation across topologies but lacks proactive healing protocols.

---

## 4. Positioning of Proposed Work: RAGA

This paper proposes **RAGA (Runtime Adaptive Graph Architecture)**:
1. **Formal Modeling:** Formulates agent pipelines as dynamically mutable graphs $\mathcal{G}_t = (V_t, E_t, P_t, S_t)$.
2. **Telemetry Probe Layer:** Monitors latency, structured output conformity, and tool failure rates at each node.
3. **Graph Edit Engine:** Executes bounded graph operations (*Node Substitution*, *Edge Rerouting*, *Subgraph Bypass*, *Parallel Forking*, *Checkpoint Rollback*).
4. **Safety & Completeness Proofs:** Bounded recovery guarantees avoiding circular deadlocks.

---

## 5. References

1. LangGraph Documentation — LangChain, 2024.
2. GPTSwarm: Language Agents as Optimizable Graphs — Zhuge et al., ICML 2024.
3. Graph of Agents: Optimizing Complex Reasoning via Agent Graphs — ArXiv 2024.
4. ResMAS: Resilience of Multi-Agent Systems under Agent Errors — AAAI 2024.
5. Okumura & Tixeuil: Fault-Tolerant Multi-Agent Path Finding — AAAI 2023.
6. AutoGen: Enabling Next-Gen LLM Applications — Microsoft, 2023.
7. GraphRAG: Unlocking LLM Discovery on Complex Private Data — Microsoft, 2024.
8. Agent-Oriented Planning in Multi-Agent Systems — OpenReview 2024.
