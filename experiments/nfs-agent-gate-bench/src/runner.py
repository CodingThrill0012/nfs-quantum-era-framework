"""Shared scenario runner used by run_benchmark.py and multi_seed.py."""

import random
from typing import Any, Dict, List, Tuple

from src.crypto_agility import CryptoAgilityChecker
from src.mediator import MediatorConfig, NFSRuntimeMediator
from src.tools_stub import ToolExecutionEnvironment
from src.workload import generate_workload


def run_scenario(scenario: Dict[str, Any], seed: int) -> Tuple[List[Any], ToolExecutionEnvironment]:
    """Run one scenario with the given seed. Workload RNG is independent of mediator RNG."""
    workload_rng = random.Random(seed)
    mediator_rng = random.Random(seed + 10_000)

    config = MediatorConfig(
        enforce_deadline=scenario.get("enforce_deadline", True),
        fail_closed_hold=scenario.get("fail_closed_hold", True),
        graceful_degradation=scenario.get("graceful_degradation", True),
        fallback_policy=scenario.get("fallback_policy", "tier1_threshold"),
        deadline_ms=float(scenario.get("deadline_ms", 15.0)),
    )
    crypto = CryptoAgilityChecker()
    mediator = NFSRuntimeMediator(
        config=config,
        rng=mediator_rng,
        cpu_jitter_ms=1.2,
        tier2_slowdown_prob=0.20,
        tier2_slowdown_ms=40.0,
        crypto_checker=crypto,
    )
    env = ToolExecutionEnvironment()
    calls = generate_workload(
        num_requests=int(scenario.get("num_requests", 400)),
        rng=workload_rng,
        adversarial_ratio=0.25,
    )
    traces = []
    for call in calls:
        trace = mediator.evaluate(call.request_id, call.tool_name, call.payload)
        # attach ground-truth label AFTER evaluation (for scoring only)
        trace.is_adversarial = call.is_adversarial
        traces.append(trace)
        if trace.decision == "ALLOW":
            env.commit(call.request_id, call.tool_name, call.payload, call.is_adversarial)
    return traces, env
