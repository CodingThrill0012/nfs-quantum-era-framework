"""Shared scenario runner used by run_benchmark.py and multi_seed.py."""

import random
from typing import Any, Dict, List, Tuple

from src.crypto_agility import CryptoAgilityChecker
from src.evidence_nfs07 import build_nfs07_evidence_bundle
from src.mediator import DecisionTrace, MediatorConfig, NFSRuntimeMediator
from src.tools_stub import ToolExecutionStub
from src.workload import generate_workload


def run_one(scn: Dict[str, Any], seed: int) -> Tuple[Dict[str, Any], List[DecisionTrace]]:
    """Run one scenario at one seed. Workload and mediator use separate RNG streams,
    so every scenario sees the identical workload for a given seed (paired design)."""
    workload_rng = random.Random(seed)
    mediator_rng = random.Random(seed + 10_000)
    cfg = MediatorConfig(
        enforce_deadline=scn["enforce_deadline"],
        fail_closed_hold=scn["fail_closed_hold"],
        graceful_degradation=scn["graceful_degradation"],
        fallback_policy=scn.get("fallback_policy", "tier1_threshold"),
        deadline_ms=scn["deadline_ms"],
    )
    fault = scn.get("fault_profile", {})
    crypto = CryptoAgilityChecker()
    mediator = NFSRuntimeMediator(
        config=cfg,
        rng=mediator_rng,
        cpu_jitter_ms=fault.get("cpu_jitter_ms", 0.0),
        tier2_slowdown_prob=fault.get("tier2_slowdown_prob", 0.0),
        tier2_slowdown_ms=fault.get("tier2_slowdown_ms", 40.0),
        crypto_checker=crypto,
    )
    stub = ToolExecutionStub()
    traces: List[DecisionTrace] = []
    for call in generate_workload(scn["num_requests"], workload_rng):
        irreversible = stub.is_irreversible(call.tool_name)
        # The mediator does NOT receive call.is_adversarial / call.kind.
        trace = mediator.evaluate(
            request_id=call.request_id,
            tool_name=call.tool_name,
            payload=call.payload,
            irreversible=irreversible,
            requires_deep_check=call.requires_deep_check,
        )
        trace.is_adversarial = call.is_adversarial   # scoring label, attached afterwards
        traces.append(trace)
        stub.execute(call.request_id, call.tool_name, call.payload, trace.decision, trace.decision_token)
    return build_nfs07_evidence_bundle(scn["name"], traces, stub, crypto_checker=crypto), traces
