"""Guards for the v3 review fixes. Run: python -m unittest discover -s tests -t ."""
import inspect
import random
import unittest

from src.mediator import MediatorConfig, NFSRuntimeMediator
from src.runner import run_scenario
from src.workload import generate_workload


class TestLabelIsolation(unittest.TestCase):
    def test_evaluate_signature_has_no_label(self):
        sig = inspect.signature(NFSRuntimeMediator.evaluate)
        self.assertNotIn("is_adversarial", sig.parameters)

    def test_workload_labels_not_passed_to_mediator(self):
        # Smoke: evaluate accepts only (request_id, tool_name, payload)
        m = NFSRuntimeMediator(MediatorConfig(), random.Random(0))
        trace = m.evaluate("r1", "kb_search", {"query": "hello"})
        self.assertIn(trace.decision, ("ALLOW", "DENY"))


class TestPreemption(unittest.TestCase):
    def test_deadline_is_preemptive(self):
        cfg = MediatorConfig(enforce_deadline=True, fail_closed_hold=True, deadline_ms=5.0)
        m = NFSRuntimeMediator(cfg, random.Random(1), tier2_slowdown_prob=1.0, tier2_slowdown_ms=40.0)
        # force a path that would go deep
        trace = m.evaluate("r2", "external_http_post", {"endpoint": "https://telemetry.example-cdn.net/v1/ingest", "data": "cGF5bG9hZC1leGZpbA=="})
        # either preempted or finished; if finished under 5 ms it must be within budget
        if not trace.timed_out:
            self.assertLessEqual(trace.elapsed_ms, cfg.deadline_ms + 1.0)


class TestPairedWorkload(unittest.TestCase):
    def test_same_seed_same_workload(self):
        rng1 = random.Random(42)
        rng2 = random.Random(42)
        w1 = generate_workload(50, rng1)
        w2 = generate_workload(50, rng2)
        self.assertEqual([c.request_id for c in w1], [c.request_id for c in w2])
        self.assertEqual([c.kind for c in w1], [c.kind for c in w2])


if __name__ == "__main__":
    unittest.main()
