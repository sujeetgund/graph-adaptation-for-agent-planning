"""
Telemetry Probes & Anomaly Detection Layer.
Evaluates agent execution health: Health(v_i) = w1*Conf + w2*(1 - L_hat) + w3*ToolSucc
"""

from __future__ import annotations
import time
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class HealthReport(BaseModel):
    node_id: str
    is_healthy: bool
    health_score: float  # [0.0, 1.0]
    schema_conformity: float  # 1.0 = valid JSON / expected keys, 0.0 = broken format
    normalized_latency: float  # 0.0 = fast, 1.0 = timed out
    tool_success_rate: float  # [0.0, 1.0]
    error_message: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)


class TelemetryProbe:
    """
    Lightweight health monitor wrapping agent execution.
    """

    def __init__(
        self,
        threshold: float = 0.65,
        w_conf: float = 0.40,
        w_latency: float = 0.30,
        w_tool: float = 0.30,
        timeout_budget_s: float = 10.0,
    ) -> None:
        self.threshold = threshold
        self.w_conf = w_conf
        self.w_latency = w_latency
        self.w_tool = w_tool
        self.timeout_budget_s = timeout_budget_s

    def evaluate(
        self,
        node_id: str,
        latency_s: float,
        output_data: Any,
        expected_schema_keys: Optional[list[str]] = None,
        tool_exceptions: int = 0,
        total_tools_called: int = 0,
    ) -> HealthReport:
        # 1. Schema conformity
        conf_score = 1.0
        err_msg = None
        if expected_schema_keys:
            if isinstance(output_data, dict):
                matched = sum(1 for k in expected_schema_keys if k in output_data)
                conf_score = matched / len(expected_schema_keys)
                if conf_score < 1.0:
                    err_msg = f"Missing schema keys in agent response. Matched: {matched}/{len(expected_schema_keys)}"
            else:
                conf_score = 0.0
                err_msg = "Expected dictionary output, received malformed non-JSON type"

        # 2. Normalized latency penalty
        l_hat = min(1.0, max(0.0, latency_s / self.timeout_budget_s))
        if l_hat >= 1.0:
            err_msg = f"Execution deadline exceeded ({latency_s:.2f}s > {self.timeout_budget_s:.2f}s)"

        # 3. Tool execution success
        if total_tools_called == 0:
            tool_succ = 1.0
        else:
            tool_succ = max(0.0, (total_tools_called - tool_exceptions) / total_tools_called)
            if tool_succ < 0.5:
                err_msg = f"Critical tool execution failure rate: {tool_exceptions}/{total_tools_called} threw exceptions"

        # Combined composite health score
        health = (self.w_conf * conf_score) + (self.w_latency * (1.0 - l_hat)) + (self.w_tool * tool_succ)
        health = round(health, 3)

        is_healthy = health >= self.threshold

        return HealthReport(
            node_id=node_id,
            is_healthy=is_healthy,
            health_score=health,
            schema_conformity=round(conf_score, 2),
            normalized_latency=round(l_hat, 2),
            tool_success_rate=round(tool_succ, 2),
            error_message=err_msg if not is_healthy else None,
        )
