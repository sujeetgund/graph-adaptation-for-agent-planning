"""
Controlled Synthetic Fault Injection Shim.
Implements the 4 fault categories specified in docs/evaluation_plan.md:
  1. Crash / Timeout (exceeds latency budget or connection drop)
  2. Tool / Schema Violation (missing JSON keys / malformed output / tool exceptions)
  3. Semantic Drift / Hallucination (verifier quality score below threshold)
  4. Context Limit Exceeded (token length > context budget)

Deterministic seeded RNG ensures full reproducibility across runs & baselines.
"""

from __future__ import annotations
import random
from typing import Any, Dict, Optional

from src.raga.graph import AgentGraph, AgentNode
from src.raga.runtime import NodeExecutionOutput


# Default fault-type mixture (matches typical MAS failure distributions)
DEFAULT_FAULT_MIX = {
    "crash_timeout": 0.25,
    "schema_violation": 0.30,
    "semantic_drift": 0.25,
    "context_overflow": 0.20,
}


class FaultInjector:
    """
    Injects controlled synthetic faults into simulated multi-agent node executions
    with probability P_fault in {0.0, 0.1, 0.2, 0.3, 0.5}.
    """

    def __init__(
        self,
        fault_rate: float = 0.0,
        seed: int = 42,
        fault_mix: Optional[Dict[str, float]] = None,
        timeout_budget_s: float = 10.0,
        context_token_limit: int = 8192,
    ) -> None:
        self.fault_rate = fault_rate
        self.rng = random.Random(seed)
        self.fault_mix = fault_mix or dict(DEFAULT_FAULT_MIX)
        self.timeout_budget_s = timeout_budget_s
        self.context_token_limit = context_token_limit
        self._cats = list(self.fault_mix.keys())
        self._weights = [self.fault_mix[k] for k in self._cats]
        self.injected_counts: Dict[str, int] = {k: 0 for k in self._cats}

    def reset_counts(self) -> None:
        for k in self.injected_counts:
            self.injected_counts[k] = 0

    def _pick_fault(self) -> str:
        return self.rng.choices(self._cats, weights=self._weights, k=1)[0]

    def execute_node(self, node: AgentNode, graph: AgentGraph, is_backup: bool = False) -> NodeExecutionOutput:
        """
        Simulates execution of `node` with optional fault injection.
        Backup/alternative model nodes experience slightly reduced correlated fault probability
        (factor 0.45x) modeling heterogeneous model/tool redundancy.
        """
        effective_rate = self.fault_rate * (0.45 if is_backup else 1.0)
        # Small natural jitter in latency and tokens
        jitter = self.rng.uniform(0.85, 1.15)
        base_lat = node.base_latency_s * jitter
        base_tok = int(node.token_cost_estimate * self.rng.uniform(0.90, 1.12))

        healthy_output: Dict[str, Any] = {
            k: f"ok_{node.id}_{k}" for k in (node.expected_schema_keys or ["result"])
        }

        if self.rng.random() >= effective_rate:
            return NodeExecutionOutput(
                output_data=healthy_output,
                latency_s=round(base_lat, 3),
                tokens_used=base_tok,
                tool_exceptions=0,
                total_tools_called=max(1, len(node.assigned_tools)) if node.assigned_tools else 0,
                semantic_score=round(self.rng.uniform(0.82, 0.99), 3),
                context_tokens=int(self.rng.uniform(1200, 3800)),
                crashed=False,
            )

        fault = self._pick_fault()
        self.injected_counts[fault] = self.injected_counts.get(fault, 0) + 1

        if fault == "crash_timeout":
            return NodeExecutionOutput(
                output_data=None,
                latency_s=round(self.timeout_budget_s + self.rng.uniform(1.0, 4.5), 3),
                tokens_used=int(base_tok * 0.4),
                tool_exceptions=1,
                total_tools_called=1,
                semantic_score=0.0,
                context_tokens=2000,
                crashed=True,
                error_message="Simulated HTTP 504 / connection timeout",
            )

        if fault == "schema_violation":
            keys = node.expected_schema_keys or ["result", "citations"]
            # Drop at least half of mandatory keys
            partial = {keys[0]: "partial_data"} if len(keys) >= 2 else "malformed_non_json"
            return NodeExecutionOutput(
                output_data=partial,
                latency_s=round(base_lat * 1.25, 3),
                tokens_used=base_tok,
                tool_exceptions=1,
                total_tools_called=max(1, len(node.assigned_tools) or 1),
                semantic_score=0.65,
                context_tokens=2400,
                crashed=False,
                error_message="Pydantic schema validation error: missing mandatory keys",
            )

        if fault == "semantic_drift":
            return NodeExecutionOutput(
                output_data=healthy_output,
                latency_s=round(base_lat * 1.15, 3),
                tokens_used=int(base_tok * 1.2),
                tool_exceptions=0,
                total_tools_called=len(node.assigned_tools),
                semantic_score=round(self.rng.uniform(0.15, 0.42), 3),
                context_tokens=2800,
                crashed=False,
                error_message="Verifier flagged hallucinated/ungrounded output",
            )

        # context_overflow
        return NodeExecutionOutput(
            output_data=healthy_output,
            latency_s=round(base_lat * 1.4, 3),
            tokens_used=int(base_tok * 1.8),
            tool_exceptions=0,
            total_tools_called=0,
            semantic_score=0.55,
            context_tokens=self.context_token_limit + self.rng.randint(500, 3500),
            crashed=False,
            error_message="Context window limit exceeded during multi-turn iteration",
        )
