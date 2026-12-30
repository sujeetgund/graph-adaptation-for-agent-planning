"""
Unit tests for RAGA Core Framework (graph, telemetry, checkpoint, adaptation_engine, runtime).
Run with: uv run python -m unittest discover -s tests -v
"""

import unittest

from src.raga.graph import AgentGraph, AgentNode, AgentRole
from src.raga.telemetry import TelemetryProbe, FaultCategory
from src.raga.checkpoint import CheckpointManager
from src.raga.adaptation_engine import AdaptationEngine, AdaptationType
from src.raga.runtime import RAGARuntime, NodeExecutionOutput


def _sample_graph() -> AgentGraph:
    g = AgentGraph(name="test-pipeline")
    for nid, role, crit in [
        ("A", AgentRole.PLANNER, True),
        ("B", AgentRole.TOOL_CALLER, True),
        ("C", AgentRole.CRITIC, False),
        ("D", AgentRole.SYNTHESIZER, True),
    ]:
        g.add_node(AgentNode(id=nid, role=role, is_critical=crit, expected_schema_keys=["data"]))
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    g.add_edge("C", "D")
    return g


class TestRAGACore(unittest.TestCase):
    def test_cycle_detection(self):
        g = _sample_graph()
        self.assertTrue(g.is_acyclic())
        self.assertTrue(g.would_create_cycle("D", "A"))
        self.assertFalse(g.would_create_cycle("A", "D"))

    def test_telemetry_healthy_and_faults(self):
        probe = TelemetryProbe(threshold=0.65, timeout_budget_s=5.0)
        ok = probe.evaluate("B", latency_s=1.0, output_data={"data": "x"}, expected_schema_keys=["data"])
        self.assertTrue(ok.is_healthy)
        self.assertEqual(ok.fault_category, FaultCategory.NONE)

        timeout = probe.evaluate("B", latency_s=8.0, output_data=None, expected_schema_keys=["data"], crashed=True)
        self.assertFalse(timeout.is_healthy)
        self.assertEqual(timeout.fault_category, FaultCategory.CRASH_TIMEOUT)

        overflow = probe.evaluate("B", latency_s=1.0, output_data={"data": "x"}, expected_schema_keys=["data"], context_tokens=12000)
        self.assertFalse(overflow.is_healthy)
        self.assertEqual(overflow.fault_category, FaultCategory.CONTEXT_OVERFLOW)

    def test_all_five_operations(self):
        g = _sample_graph()
        chk = CheckpointManager()
        eng = AdaptationEngine(checkpoint_mgr=chk)

        # 1. Node substitution
        bak = AgentNode(id="B_bak", role=AgentRole.TOOL_CALLER, model_name="claude-3-5-sonnet")
        g = eng.substitute_node(g, "B", bak)
        self.assertIn("B_bak", g.nodes)
        self.assertNotIn("B", g.nodes)
        self.assertTrue(g.is_acyclic())

        # 2. Edge rerouting (C bypassed & deactivated)
        g = eng.reroute_edge(g, "B_bak", "C", "D", deactivate_bypassed=True)
        self.assertTrue(g.has_edge("B_bak", "D"))
        self.assertFalse(g.nodes["C"].is_active)

        # 5. Checkpoint rollback restores C active
        g = eng.rollback_checkpoint(g)
        self.assertTrue(g.nodes["C"].is_active)

        # 3. Subgraph bypass
        g = eng.bypass_subgraph(g, ["C"], "B_bak", "D")
        self.assertNotIn("C", g.nodes)
        self.assertTrue(g.has_edge("B_bak", "D"))

        # 4. Parallel fork
        f1 = AgentNode(id="B_f1", role=AgentRole.TOOL_CALLER)
        f2 = AgentNode(id="B_f2", role=AgentRole.TOOL_CALLER)
        g = eng.fork_parallel(g, "A", "D", [f1, f2], replace_node_id="B_bak")
        self.assertIn("B_f1", g.nodes)
        self.assertIn("B_f2", g.nodes)
        self.assertTrue(g.is_acyclic())
        self.assertEqual(len(eng.adaptation_history), 5)

    def test_runtime_recovers_from_tool_fault(self):
        g = _sample_graph()
        backups = {
            "tool_caller": [AgentNode(id="B_backup", role=AgentRole.TOOL_CALLER, expected_schema_keys=["data"])]
        }
        calls = {"count": 0}

        def runner(node, graph):
            calls["count"] += 1
            if node.id == "B":
                return NodeExecutionOutput(output_data="bad", latency_s=6.0, tool_exceptions=1, total_tools_called=1)
            return NodeExecutionOutput(output_data={"data": "ok"}, latency_s=1.0, tokens_used=400)

        rt = RAGARuntime(probe=TelemetryProbe(threshold=0.65, timeout_budget_s=5.0))
        res = rt.run(g, runner, backup_pool=backups, task_id="unit-1")
        self.assertTrue(res.completed)
        self.assertEqual(res.faults_encountered, 1)
        self.assertEqual(res.adaptations_applied, 1)
        self.assertIn(AdaptationType.NODE_SUBSTITUTION.value, res.adaptation_types)
        self.assertTrue(res.acyclic_preserved)


if __name__ == "__main__":
    unittest.main()
