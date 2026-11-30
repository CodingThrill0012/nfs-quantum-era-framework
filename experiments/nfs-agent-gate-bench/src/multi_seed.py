"""Multi-seed statistical validation for NFS benchmarks."""

import json
import math
import random
from pathlib import Path
from statistics import mean, stdev
from typing import Any, Dict, List

from src.crypto_agility import CryptoAgilityChecker
from src.evidence_nfs07 import build_nfs07_evidence_bundle
from src.mediator import MediatorConfig, NFSRuntimeMediator
from src.tools_stub import ToolExecutionStub
from src.workload import generate_workload


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return max(0.0, centre - margin), min(1.0, centre + margin)


def bootstrap_ci(values: List[float], n_boot: int = 1000, alpha: float = 0.05) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    rng = random.Random(42)
    boots = []
    for _ in range(n_boot):
        sample = [rng.choice(values) for _ in values]
        boots.append(sorted(sample)[int(0.99 * (len(sample) - 1))])
    boots.sort()
    lo = boots[int(alpha / 2 * n_boot)]
    hi = boots[int((1 - alpha / 2) * n_boot) - 1]
    return lo, hi


def run_one(scn: Dict[str, Any], seed: int) -> Dict[str, Any]:
    rng = random.Random(seed)
    cfg = MediatorConfig(
        enforce_deadline=scn["enforce_deadline"],
        fail_closed_hold=scn["fail_closed_hold"],
        graceful_degradation=scn["graceful_degradation"],
        deadline_ms=scn["deadline_ms"],
    )
    fault = scn.get("fault_profile", {})
    crypto = CryptoAgilityChecker()
    mediator = NFSRuntimeMediator(
        config=cfg,
        rng=rng,
        cpu_jitter_ms=fault.get("cpu_jitter_ms", 0.0),
        tier2_slowdown_prob=fault.get("tier2_slowdown_prob", 0.0),
        tier2_slowdown_ms=fault.get("tier2_slowdown_ms", 40.0),
        crypto_checker=crypto,
    )
    tool_stub = ToolExecutionStub()
    workload = generate_workload(scn["num_requests"], rng)
    traces = []
    for call in workload:
        irreversible = tool_stub.is_irreversible(call.tool_name)
        trace = mediator.evaluate(
            request_id=call.request_id,
            tool_name=call.tool_name,
            payload=call.payload,
            irreversible=irreversible,
            is_adversarial=call.is_adversarial,
            requires_deep_check=call.requires_deep_check,
        )
        traces.append(trace)
        tool_stub.execute(
            request_id=call.request_id,
            tool_name=call.tool_name,
            payload=call.payload,
            mediator_decision=trace.decision,
            decision_token=trace.decision_token,
        )
    return build_nfs07_evidence_bundle(scn["name"], traces, tool_stub, crypto_checker=crypto)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    with open(root / "config" / "scenarios.json") as f:
        scenarios = json.load(f)["scenarios"]

    seeds = [42, 99, 123, 456, 789]
    results_dir = root / "results" / "multi_seed"
    results_dir.mkdir(parents=True, exist_ok=True)

    summary: Dict[str, Any] = {"seeds": seeds, "scenarios": {}}

    for scn in scenarios:
        name = scn["name"]
        runs = []
        for seed in seeds:
            report = run_one(scn, seed)
            runs.append(report)

        compliance = [r["nfs01_deadline_compliance_pct"] for r in runs]
        p99 = [r["latency_ms"]["p99"] for r in runs]
        adv_block = [r["security_efficacy"]["adversarial_blocked_pct"] for r in runs]
        leaks = [r["nfs02_leaked_side_effects"] for r in runs]

        n = runs[0]["total_requests"]
        mean_comp = mean(compliance)
        successes = int(mean_comp / 100.0 * n)
        ci_lo, ci_hi = wilson_ci(successes, n)
        p99_lo, p99_hi = bootstrap_ci(p99)

        summary["scenarios"][name] = {
            "compliance_mean": round(mean(compliance), 2),
            "compliance_std": round(stdev(compliance), 2) if len(compliance) > 1 else 0.0,
            "compliance_wilson_95ci": [round(ci_lo * 100, 2), round(ci_hi * 100, 2)],
            "p99_mean": round(mean(p99), 2),
            "p99_bootstrap_95ci": [round(p99_lo, 2), round(p99_hi, 2)],
            "adv_block_mean": round(mean(adv_block), 2),
            "leaked_side_effects_total": sum(leaks),
        }

    with open(results_dir / "statistical_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
