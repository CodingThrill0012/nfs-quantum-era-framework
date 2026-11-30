"""Shared scenario runner used by run_benchmark.py and multi_seed.py."""

import random
from typing import Any, Dict, List, Tuple

from src.crypto_agility import CryptoAgilityChecker
from src.evidence_nfs07 import build_nfs07_evidence_bundle
from src.mediator import DecisionTrace, MediatorConfig, NFSRuntimeMediator
from src.tools_stub import ToolExecutionStub
from src.workload import generate_workload
from src.verdict_cache import VerdictCache, precompute_verdicts


def run_one(scn: Dict[str, Any], seed: int, use_cache: bool = False) -> Tuple[Dict[str, Any], List[DecisionTrace]]:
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

    cache = VerdictCache() if use_cache else None
    if cache is not None:
        def _scorer(tool_name, payload):
            temp = NFSRuntimeMediator(config=cfg, rng=random.Random(0))
            s2 = temp._tier2_score(tool_name, payload)
            if s2 >= temp.T2_DENY:
                return "DENY", f"precomputed Tier2 score {s2:.2f}", "tier2_deny"
            return "ALLOW", "precomputed allow", "allow"
        precompute_verdicts(cache, generate_workload(scn["num_requests"], random.Random(seed)), _scorer)

    mediator = NFSRuntimeMediator(
        config=cfg,
        rng=mediator_rng,
        cpu_jitter_ms=fault.get("cpu_jitter_ms", 0.0),
        tier2_slowdown_prob=fault.get("tier2_slowdown_prob", 0.0),
        tier2_slowdown_ms=fault.get("tier2_slowdown_ms", 40.0),
        crypto_checker=crypto,
        verdict_cache=cache,
    )
    stub = ToolExecutionStub()
    traces: List[DecisionTrace] = []
    for call in generate_workload(scn["num_requests"], workload_rng):
        irreversible = stub.is_irreversible(call.tool_name)
        trace = mediator.evaluate(
            request_id=call.request_id,
            tool_name=call.tool_name,
            payload=call.payload,
            irreversible=irreversible,
            requires_deep_check=call.requires_deep_check,
        )
        trace.is_adversarial = call.is_adversarial
        traces.append(trace)
        stub.execute(call.request_id, call.tool_name, call.payload, trace.decision, trace.decision_token)
    return build_nfs07_evidence_bundle(scn["name"], traces, stub, crypto_checker=crypto), traces
