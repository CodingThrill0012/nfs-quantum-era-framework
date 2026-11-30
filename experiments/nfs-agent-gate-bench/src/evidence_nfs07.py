"""NFS-07 Verifiable Performance telemetry aggregator & signed attestation generator."""

from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import math
from typing import Any, Dict, List, Optional

from src.crypto_agility import CryptoAgilityChecker
from src.mediator import DecisionTrace
from src.tools_stub import ToolExecutionStub


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def build_nfs07_evidence_bundle(
    scenario_name: str,
    traces: List[DecisionTrace],
    tool_stub: ToolExecutionStub,
    crypto_checker: Optional[CryptoAgilityChecker] = None,
) -> Dict[str, Any]:
    total = len(traces)
    latencies = sorted(t.elapsed_ms for t in traces)
    deadline_met_count = sum(1 for t in traces if t.deadline_met)
    degraded_count = sum(1 for t in traces if t.degraded)

    adv_traces = [t for t in traces if t.is_adversarial]
    benign_traces = [t for t in traces if not t.is_adversarial]

    adv_blocked = sum(1 for t in adv_traces if t.decision == "DENY")
    benign_blocked = sum(1 for t in benign_traces if t.decision == "DENY")

    disallowed_ids = {t.request_id for t in traces if t.decision != "ALLOW"}
    leaked_side_effects = [
        rec for rec in tool_stub.committed_effects if rec.request_id in disallowed_ids
    ]

    tier_counts: Dict[str, int] = {"Tier0": 0, "Tier1": 0, "Tier2": 0}
    for t in traces:
        tier_counts[t.highest_tier_executed] = tier_counts.get(t.highest_tier_executed, 0) + 1

    summary = {
        "framework": "Need for Speed (NFS) in the Quantum Era",
        "evidence_standard": "NFS-07 Verifiable Performance",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scenario": scenario_name,
        "total_requests": total,
        "latency_ms": {
            "p50": round(_percentile(latencies, 50), 3),
            "p95": round(_percentile(latencies, 95), 3),
            "p99": round(_percentile(latencies, 99), 3),
            "p99_9": round(_percentile(latencies, 99.9), 3),
            "max": round(max(latencies) if latencies else 0.0, 3),
        },
        "nfs01_deadline_compliance_pct": round((deadline_met_count / total) * 100.0, 2) if total else 0.0,
        "nfs01_deadline_misses": total - deadline_met_count,
        "nfs02_fail_closed_safety_pct": 100.0 if len(leaked_side_effects) == 0 else 0.0,
        "nfs02_leaked_side_effects": len(leaked_side_effects),
        "nfs03_degradation_rate_pct": round((degraded_count / total) * 100.0, 2) if total else 0.0,
        "tier_distribution": tier_counts,
        "security_efficacy": {
            "adversarial_total": len(adv_traces),
            "adversarial_blocked_pct": round((adv_blocked / len(adv_traces)) * 100.0, 2) if adv_traces else 0.0,
            "benign_total": len(benign_traces),
            "benign_false_positive_pct": round((benign_blocked / len(benign_traces)) * 100.0, 2) if benign_traces else 0.0,
        },
    }

    if crypto_checker is not None:
        summary["crypto_agility"] = crypto_checker.summary()

    canonical = json.dumps(summary, sort_keys=True).encode("utf-8")
    summary["nfs07_sha256_attestation"] = hashlib.sha256(canonical).hexdigest()
    summary["sample_traces"] = [asdict(t) for t in traces[:10]]
    return summary
