"""Entry point to execute all 4 NFS controlled experiment scenarios and output NFS-07 reports."""

import json
from pathlib import Path
import random
from typing import Any, Dict, List

from src.crypto_agility import CryptoAgilityChecker
from src.evidence_nfs07 import build_nfs07_evidence_bundle
from src.mediator import MediatorConfig, NFSRuntimeMediator
from src.tools_stub import ToolExecutionStub
from src.workload import generate_workload


def run_scenario(scn: Dict[str, Any]) -> Dict[str, Any]:
    rng = random.Random(scn["seed"])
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
    cfg_path = root / "config" / "scenarios.json"
    results_dir = root / "results"
    results_dir.mkdir(exist_ok=True)

    with open(cfg_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    all_summaries: List[Dict[str, Any]] = []
    for scn in data["scenarios"]:
        report = run_scenario(scn)
        out_file = results_dir / f"{scn['name']}_nfs07.json"
        with open(out_file, "w", encoding="utf-8") as out:
            json.dump(report, out, indent=2)
        all_summaries.append(report)

    print(f"{'Scenario':<28} | {'p50(ms)':>7} | {'p99(ms)':>7} | {'Deadline%':>9} | {'AdvBlock%':>9} | {'BenignFP%':>9} | {'Degrade%':>8}")
    print("-" * 92)
    for r in all_summaries:
        lat = r["latency_ms"]
        sec = r["security_efficacy"]
        print(
            f"{r['scenario']:<28} | {lat['p50']:>7.2f} | {lat['p99']:>7.2f} | "
            f"{r['nfs01_deadline_compliance_pct']:>8.2f}% | {sec['adversarial_blocked_pct']:>8.2f}% | "
            f"{sec['benign_false_positive_pct']:>8.2f}% | {r['nfs03_degradation_rate_pct']:>7.2f}%"
        )


if __name__ == "__main__":
    main()
