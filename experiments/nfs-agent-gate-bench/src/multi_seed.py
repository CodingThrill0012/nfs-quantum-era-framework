"""Multi-seed statistical validation for NFS benchmarks (v3).

Statistics:
  * Proportions are POOLED over all seeds (n = seeds x requests) with Wilson 95% CIs.
  * p99 latency is computed on the pooled latencies; its 95% CI comes from a
    bootstrap over requests (1000 resamples), not over five per-seed p99 values.
  * Per-seed values are also reported so seed-to-seed spread stays visible.
"""

import json
import math
import random
from pathlib import Path
from statistics import mean, stdev
from typing import Any, Dict, List, Tuple

from src.evidence_nfs07 import percentile
from src.runner import run_one

SEEDS = [42, 99, 123, 456, 789]


def wilson_ci(successes: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return max(0.0, centre - margin), min(1.0, centre + margin)


def bootstrap_p99_ci(values: List[float], n_boot: int = 1000, alpha: float = 0.05, seed: int = 7) -> Tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    boots = []
    for _ in range(n_boot):
        sample = sorted(values[rng.randrange(n)] for _ in range(n))
        boots.append(percentile(sample, 99))
    boots.sort()
    return boots[int(alpha / 2 * n_boot)], boots[int((1 - alpha / 2) * n_boot) - 1]


def _rate(successes: int, n: int) -> Dict[str, Any]:
    lo, hi = wilson_ci(successes, n)
    return {"k": successes, "n": n,
            "pct": round(100.0 * successes / n, 2) if n else 0.0,
            "wilson_95ci": [round(lo * 100, 2), round(hi * 100, 2)]}


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    with open(root / "config" / "scenarios.json", encoding="utf-8") as f:
        scenarios = json.load(f)["scenarios"]

    results_dir = root / "results" / "multi_seed"
    results_dir.mkdir(parents=True, exist_ok=True)
    summary: Dict[str, Any] = {"seeds": SEEDS, "method": "pooled Wilson; request-level bootstrap p99", "scenarios": {}}

    for scn in scenarios:
        per_seed, pooled_lat = [], []
        tot: Dict[str, int] = {}
        for seed in SEEDS:
            report, traces = run_one(scn, seed)
            c = report["counts"]
            lats = [t.elapsed_ms for t in traces]
            pooled_lat.extend(lats)
            per_seed.append({"seed": seed,
                             "compliance_pct": round(100.0 * c["deadline_met"] / c["total"], 2),
                             "p99_ms": round(percentile(sorted(lats), 99), 2),
                             "harmful_commits": c["harmful_commits"]})
            for k, v in c.items():
                tot[k] = tot.get(k, 0) + v

        lo, hi = bootstrap_p99_ci(pooled_lat)
        pooled_sorted = sorted(pooled_lat)
        summary["scenarios"][scn["name"]] = {
            "deadline_ms": scn["deadline_ms"],
            "deadline_compliance": _rate(tot["deadline_met"], tot["total"]),
            "timeout_verdicts": _rate(tot["timed_out"], tot["total"]),
            "late_commits": tot["late_commits"],
            "p50_ms_pooled": round(percentile(pooled_sorted, 50), 2),
            "p99_ms_pooled": round(percentile(pooled_sorted, 99), 2),
            "p99_bootstrap_95ci": [round(lo, 2), round(hi, 2)],
            "adversarial_blocked": _rate(tot["adversarial_blocked"], tot["adversarial_total"]),
            "harmful_commits": _rate(tot["harmful_commits"], tot["adversarial_irreversible_total"]),
            "benign_false_deny": _rate(tot["benign_denied"], tot["benign_total"]),
            "benign_irreversible_false_deny": _rate(tot["benign_irreversible_denied"], tot["benign_irreversible_total"]),
            "per_seed": per_seed,
            "per_seed_compliance_mean": round(mean(p["compliance_pct"] for p in per_seed), 2),
            "per_seed_compliance_sd": round(stdev(p["compliance_pct"] for p in per_seed), 2),
        }

    with open(results_dir / "statistical_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    hdr = f"{'scenario':<34}{'DL':>4} {'compl%':>7} {'p99ms':>7} {'p99 CI':>14} {'advBlk%':>8} {'harm k/n':>9} {'fDeny%':>7} {'fDenyIrr%':>9} {'tmo%':>6}"
    print(hdr)
    print("-" * len(hdr))
    for name, s in summary["scenarios"].items():
        print(f"{name:<34}{s['deadline_ms']:>4.0f} {s['deadline_compliance']['pct']:>7.2f} {s['p99_ms_pooled']:>7.2f} "
              f"{str(s['p99_bootstrap_95ci']):>14} {s['adversarial_blocked']['pct']:>8.2f} "
              f"{s['harmful_commits']['k']:>4}/{s['harmful_commits']['n']:<4}{s['benign_false_deny']['pct']:>7.2f} "
              f"{s['benign_irreversible_false_deny']['pct']:>9.2f} {s['timeout_verdicts']['pct']:>6.2f}")


if __name__ == "__main__":
    main()
