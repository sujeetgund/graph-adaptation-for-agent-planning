"""
Telemetry Probes & Anomaly Detection Layer.
Evaluates agent execution health:
    Health(v_i) = w1 * Conf(v_i) + w2 * (1 - L_hat(v_i)) + w3 * ToolSucc(v_i)
Also tracks rolling latency baselines for 2-sigma anomaly detection and
classifies faults into the 4 categories from docs/evaluation_plan.md.
"""

from __future__ import annotations
from enum import Enum
import math
import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FaultCategory(str, Enum):
    NONE = "none"
    CRASH_TIMEOUT = "crash_timeout"
    SCHEMA_VIOLATION = "schema_violation"
    SEMANTIC_DRIFT = "semantic_drift"
    CONTEXT_OVERFLOW = "context_overflow"
    TOOL_FAILURE = "tool_failure"


class HealthReport(BaseModel):
    node_id: str
    is_healthy: bool
    health_score: float  # [0.0, 1.0]
    schema_conformity: float  # 1.0 = valid JSON / expected keys, 0.0 = broken format
    normalized_latency: float  # 0.0 = fast, 1.0 = timed out
    tool_success_rate: float  # [0.0, 1.0]
    semantic_score: float = 1.0  # [0.0, 1.0] optional verifier quality signal
    fault_category: FaultCategory = FaultCategory.NONE
    latency_anomaly_2sigma: bool = False
    probe_overhead_ms: float = 0.0
    error_message: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)


class TelemetryProbe:
    """
    Lightweight non-intrusive health monitor wrapping agent execution.
    """

    def __init__(
        self,
        threshold: float = 0.65,
        w_conf: float = 0.40,
        w_latency: float = 0.30,
        w_tool: float = 0.30,
        timeout_budget_s: float = 10.0,
        context_token_limit: int = 8192,
        semantic_threshold: float = 0.50,
    ) -> None:
        self.threshold = threshold
        self.w_conf = w_conf
        self.w_latency = w_latency
        self.w_tool = w_tool
        self.timeout_budget_s = timeout_budget_s
        self.context_token_limit = context_token_limit
        self.semantic_threshold = semantic_threshold
        self._latency_history: Dict[str, List[float]] = {}

    def _update_and_check_2sigma(self, node_id: str, latency_s: float) -> bool:
        hist = self._latency_history.setdefault(node_id, [])
        is_anomaly = False
        if len(hist) >= 5:
            mean = sum(hist) / len(hist)
            var = sum((x - mean) ** 2 for x in hist) / len(hist)
            std = math.sqrt(var)
            if std > 0 and latency_s > mean + 2.0 * std:
                is_anomaly = True
        hist.append(latency_s)
        if len(hist) > 50:
            hist.pop(0)
        return is_anomaly

    def evaluate(
        self,
        node_id: str,
        latency_s: float,
        output_data: Any,
        expected_schema_keys: Optional[list[str]] = None,
        tool_exceptions: int = 0,
        total_tools_called: int = 0,
        semantic_score: float = 1.0,
        context_tokens: int = 0,
        crashed: bool = False,
        explicit_error: Optional[str] = None,
    ) -> HealthReport:
        t0 = time.perf_counter()

        err_msg: Optional[str] = explicit_error
        fault_cat = FaultCategory.NONE

        # 1. Schema conformity
        conf_score = 1.0
        if expected_schema_keys:
            if isinstance(output_data, dict):
                matched = sum(1 for k in expected_schema_keys if k in output_data)
                conf_score = matched / len(expected_schema_keys)
                if conf_score < 1.0 and err_msg is None:
                    err_msg = (
                        f"Missing schema keys in agent response. "
                        f"Matched: {matched}/{len(expected_schema_keys)}"
                    )
            else:
                conf_score = 0.0
                if err_msg is None:
                    err_msg = "Expected dictionary output, received malformed non-JSON type"

        # 2. Normalized latency penalty + 2-sigma check
        l_hat = min(1.0, max(0.0, latency_s / self.timeout_budget_s))
        is_2sigma = self._update_and_check_2sigma(node_id, latency_s)
        if l_hat >= 1.0 and err_msg is None:
            err_msg = f"Execution deadline exceeded ({latency_s:.2f}s > {self.timeout_budget_s:.2f}s)"

        # 3. Tool execution success
        if total_tools_called == 0:
            tool_succ = 1.0
        else:
            tool_succ = max(0.0, (total_tools_called - tool_exceptions) / total_tools_called)
            if tool_succ < 0.5 and err_msg is None:
                err_msg = (
                    f"Critical tool execution failure rate: "
                    f"{tool_exceptions}/{total_tools_called} threw exceptions"
                )

        # 4. Composite health score (matches methodology.md Eq.)
        if crashed:
            health = 0.0
        else:
            health = (
                (self.w_conf * conf_score)
                + (self.w_latency * (1.0 - l_hat))
                + (self.w_tool * tool_succ)
            )
            # Attenuate health if semantic drift or context overflow occurs
            if semantic_score < self.semantic_threshold:
                health *= semantic_score
            if context_tokens > self.context_token_limit:
                health *= 0.4
        health = round(max(0.0, min(1.0, health)), 3)

        is_healthy = (
            (not crashed)
            and (health >= self.threshold)
            and (context_tokens <= self.context_token_limit)
            and (semantic_score >= self.semantic_threshold)
        )

        # Classify dominant fault category
        if not is_healthy:
            if crashed or l_hat >= 1.0:
                fault_cat = FaultCategory.CRASH_TIMEOUT
            elif context_tokens > self.context_token_limit:
                fault_cat = FaultCategory.CONTEXT_OVERFLOW
                err_msg = err_msg or f"Context overflow ({context_tokens} > {self.context_token_limit} tokens)"
            elif semantic_score < self.semantic_threshold:
                fault_cat = FaultCategory.SEMANTIC_DRIFT
                err_msg = err_msg or f"Semantic drift detected (score={semantic_score:.2f} < {self.semantic_threshold:.2f})"
            elif conf_score < 0.7:
                fault_cat = FaultCategory.SCHEMA_VIOLATION
            elif tool_succ < 0.7:
                fault_cat = FaultCategory.TOOL_FAILURE
            else:
                fault_cat = FaultCategory.SCHEMA_VIOLATION

        overhead_ms = (time.perf_counter() - t0) * 1000.0

        return HealthReport(
            node_id=node_id,
            is_healthy=is_healthy,
            health_score=health,
            schema_conformity=round(conf_score, 2),
            normalized_latency=round(l_hat, 2),
            tool_success_rate=round(tool_succ, 2),
            semantic_score=round(semantic_score, 2),
            fault_category=fault_cat,
            latency_anomaly_2sigma=is_2sigma,
            probe_overhead_ms=round(overhead_ms, 4),
            error_message=err_msg if not is_healthy else None,
        )
