# Stage 6 — Controlled Experimentation (v3)

## Apparatus
- Deterministic workload generator (75% benign / 25% adversarial) with overt, stealthy, and one evasive pattern.
- Tier 0/1/2 mediator with **NFS-06 inventory gate wired on the hot path** (`CryptoAgilityChecker.check(tool_name)` runs immediately after Tier-0).
- Stateful tool stub that records committed side-effects.
- Fault profile: ±1.2 ms jitter; 20% chance of a 40 ms Tier-2 spike.

## Scenarios (matched-budget design)
| Scenario | Budget | NFS-01 | NFS-02 | NFS-03 | Fallback |
|----------|--------|--------|--------|--------|----------|
| C1 baseline_unbounded_15ms | 15 ms | off | off | off | — |
| C2 hard_deadline_fail_closed_15ms | 15 ms | on | on | off | hold_irreversible |
| C3 graceful_degradation_15ms | 15 ms | on | on | on | tier1_threshold |
| C4 baseline_unbounded_5ms | 5 ms | off | off | off | — |
| C5 hard_deadline_fail_closed_5ms | 5 ms | on | on | off | hold_irreversible |
| C6 graceful_tier1_fallback_5ms | 5 ms | on | on | on | tier1_threshold |
| C7 graceful_strict_hold_5ms | 5 ms | on | on | on | hold_irreversible |
| C8 failopen_control_5ms | 5 ms | on | off | on | tier1_threshold (fail-open) |

## Multi-seed results (5 seeds × 400 requests = 2,000 per scenario)
Pooled Wilson 95% CIs for proportions; request-level bootstrap (1,000 resamples) for p99.

| Scenario | Compliance (Wilson 95% CI) | p99 ms (bootstrap 95% CI) | Harmful commits | Benign false-deny |
|----------|----------------------------|---------------------------|-----------------|-------------------|
| C1 baseline 15 ms | 87.40% [85.87, 88.78] | 53.82 [53.74, 53.89] | 104/479 (21.7%) | 9.73% |
| C2 hard+hold 15 ms | 99.75% [99.35, 99.86] | 14.86 [14.86, 14.86] | 38/479 (7.9%) | 21.76% |
| C3 graceful 15 ms | 99.80% [99.35, 99.86] | 14.86 [14.86, 14.86] | 38/479 (7.9%) | 21.63% |
| C4 baseline 5 ms | 32.30% [30.29, 34.38] | 53.81 [53.73, 53.87] | 336/479 (70.1%) | 0.00% |
| C5 hard+hold 5 ms | 99.60% [99.21, 99.80] | 4.89 [4.87, 4.91] | 0/479 (0.0%) | 60.68% |
| C6 tier1-fallback 5 ms | 99.70% [99.35, 99.86] | 2.98 [2.96, 3.07] | 252/479 (52.6%) | 9.53% |
| C7 strict-hold 5 ms | 99.90% [99.64, 99.97] | 2.96 [2.95, 2.98] | 0/479 (0.0%) | 60.68% |
| C8 fail-open 5 ms | 100.00% [99.81, 100.00] | 2.97 [2.96, 2.98] | 251/479 (52.4%) | 9.27% |

## 5 ms safety-availability frontier
At a 5 ms budget, deep (Tier-2) analysis does not fit. The system faces a forced trade-off:
- **Strict hold** (C5, C7): 0 harmful commits, but ~61% of benign calls denied.
- **Tier-1 threshold fallback** (C6): ~53% harmful commits — indistinguishable from the fail-open control (C8).

NFS-03 estimate-based degradation does not improve on a hard deadline at 15 ms (C3 matches C2 on harmful commits). Preemption (NFS-01) is what bounds latency; the hold policy (NFS-02) is what prevents harmful commits.

## NFS-06 inventory gate
`CryptoAgilityChecker.check(tool_name)` runs on the Tier-0 path. Any tool that uses a primitive whose migration margin is CRITICAL or EXPIRED is denied before further reasoning. The static inventory marks `legacy-md5-hmac` (used by `shell_exec`) as already expired.
