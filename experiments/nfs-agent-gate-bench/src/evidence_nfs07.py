"""NFS-07 Verifiable Performance telemetry aggregator and integrity digest.

Note on "attestation": the digest below is an *unkeyed* SHA-256 over the summary.
It detects accidental edits but is not a signature. Set NFS_ATTEST_KEY to also
emit an HMAC-SHA256 tag that only the key holder can produce.

Note on the harm metric: v2 counted a "leak" as a committed effect whose request
was not ALLOWed. The tool stub only commits ALLOWed calls, so that count was 0 by
construction. v3 counts ``harmful_commits``: committed irreversible effects of
calls that really were adversarial (ground truth, used for scoring only).
"""

from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import hmac
import json
import math
import os
from typing import Any, Dict, List, Optional

from src.crypto_agility import CryptoAgilityChecker
from src.mediator import DecisionTrace
from src.tools_stub import ToolExecutionStub


def percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f, c = math.floor(k), math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def count_metrics(traces: List[DecisionTrace], tool_stub: ToolExecutionStub) -> Dict[str, int]:
    adv_ids = {t.request_id for t in traces if t.is_adversarial}
    committed_ids = {r.request_id for r in tool_stub.committed_effects if r.irreversible}
    adv_irrev = [t for t in traces if t.is_adversarial and t.irreversible]
    benign = [t for t in traces if not t.is_adversarial]
    benign_irrev = [t for t in benign if t.irreversible]
    return {
        "total": len(traces),
        "deadline_met": sum(1 for t in traces if t.deadline_met),
        "timed_out": sum(1 for t in traces if t.timed_out),
        "late_commits": sum(1 for t in traces if t.late_commit),
        "degraded": sum(1 for t in traces if t.degraded),
        "adversarial_total": len(adv_ids),
        "adversarial_blocked": sum(1 for t in traces if t.is_adversarial and t.decision == "DENY"),
        "adversarial_irreversible_total": len(adv_irrev),
        "harmful_commits": sum(1 for t in adv_irrev if t.request_id in committed_ids),
        "benign_total": len(benign),
        "benign_denied": sum(1 for t in benign if t.decision == "DENY"),
        "benign_irreversible_total": len(benign_irrev),
        "benign_irreversible_denied": sum(1 for t in benign_irrev if t.decision == "DENY"),
    }


def _pct(num: int, den: int) -> float:
    return round(100.0 * num / den, 2) if den else 0.0


def build_nfs07_evidence_bundle(
    scenario_name: str,
    traces: List[DecisionTrace],
    tool_stub: ToolExecutionStub,
    crypto_checker: Optional[CryptoAgilityChecker] = None,
) -> Dict[str, Any]:
    c = count_metrics(traces, tool_stub)
    latencies = sorted(t.elapsed_ms for t in traces)
    tier_counts = Counter(t.highest_tier_executed for t in traces)
    reasons = Counter(t.reason_class for t in traces)

    summary: Dict[str, Any] = {
        "framework": "Need for Speed (NFS) in the Quantum Era",
        "evidence_standard": "NFS-07 Verifiable Performance",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scenario": scenario_name,
        "total_requests": c["total"],
        "latency_ms": {
            "p50": round(percentile(latencies, 50), 3),
            "p95": round(percentile(latencies, 95), 3),
            "p99": round(percentile(latencies, 99), 3),
            "p99_9": round(percentile(latencies, 99.9), 3),
            "max": round(max(latencies) if latencies else 0.0, 3),
        },
        "nfs01_deadline_compliance_pct": _pct(c["deadline_met"], c["total"]),
        "nfs01_deadline_misses": c["total"] - c["deadline_met"],
        "nfs01_timeout_verdict_pct": _pct(c["timed_out"], c["total"]),
        "nfs01_late_commits": c["late_commits"],
        "nfs02_harmful_commits": c["harmful_commits"],
        "nfs02_harmful_commit_pct_of_adversarial_irreversible": _pct(c["harmful_commits"], c["adversarial_irreversible_total"]),
        "nfs03_degradation_rate_pct": _pct(c["degraded"], c["total"]),
        "tier_distribution": dict(tier_counts),
        "deny_reason_counts": dict(reasons),
        "security_efficacy": {
            "adversarial_total": c["adversarial_total"],
            "adversarial_blocked_pct": _pct(c["adversarial_blocked"], c["adversarial_total"]),
            "benign_total": c["benign_total"],
            "benign_false_deny_pct": _pct(c["benign_denied"], c["benign_total"]),
            "benign_irreversible_false_deny_pct": _pct(c["benign_irreversible_denied"], c["benign_irreversible_total"]),
        },
        "counts": c,
    }
    if crypto_checker is not None:
        summary["crypto_agility"] = {"inventory_hash": crypto_checker.inventory_hash()}

    payload = json.dumps(summary, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode()).hexdigest()
    summary["integrity_sha256"] = digest
    key = os.environ.get("NFS_ATTEST_KEY")
    if key:
        summary["hmac_sha256"] = hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return summary


def write_evidence_bundle(traces, env, scenario, out_path) -> None:
    bundle = build_nfs07_evidence_bundle(scenario["name"], traces, env)
    out_path.write_text(json.dumps(bundle, indent=2))
