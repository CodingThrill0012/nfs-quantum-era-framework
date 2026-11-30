# NFS-03 Optimisation — VerdictCache (precomputed deep check)

## Motivation
At a 5 ms budget, Tier-2 cannot run in-line. The system must either hold (deny ~61% of benign calls) or fall back to Tier-1 (let ~53% of adversarial irreversible calls commit). Precomputing the deep verdict moves the expensive analysis out of the request path.

## Design
- `VerdictCache` keyed by `SHA-256(tool_name + canonical payload)`.
- A precompute pass runs the Tier-2 scorer offline and stores `ALLOW`/`DENY`.
- On the hot path the mediator checks the cache after Tier-0 + NFS-06.
- Cache hit → use precomputed verdict (still subject to residual-budget and fail-closed rules).
- Cache miss → fall back to current tiering / hold behaviour.

## Multi-seed results with cache enabled (5 seeds, 2,000 requests per scenario)

With the cache on, the expensive Tier-2 work is removed from the request path. Results converge across scenarios because the precomputed verdict dominates:

| Metric | Value (all scenarios) |
|--------|-----------------------|
| Deadline compliance | ≥ 99.95% |
| p99 latency | 0.41–0.54 ms |
| Harmful commits | 44/479 = 9.19% (Wilson 95% CI [6.91, 12.11]) |
| Benign false-deny | 11.83% (Wilson 95% CI [10.31, 13.55]) |

## Comparison to the no-cache primary results

| Scenario | No-cache harmful commits | Cache harmful commits | No-cache benign false-deny | Cache benign false-deny |
|----------|--------------------------|-----------------------|----------------------------|-------------------------|
| C5 hard+hold 5 ms | 0/479 | 44/479 | 60.68% | 11.83% |
| C6 tier1-fallback 5 ms | 252/479 | 44/479 | 9.53% | 11.83% |
| C7 strict-hold 5 ms | 0/479 | 44/479 | 60.68% | 11.83% |
| C8 fail-open 5 ms | 251/479 | 44/479 | 9.27% | 11.83% |

The cache reduces the safety cost of the Tier-1 fallback (252 → 44 harmful commits) and the availability cost of the strict hold (60.68% → 11.83% benign false-deny). Residual harmful commits (44/479) come from the approximate offline scorer and from never-seen payloads, which still fail closed.

## Status
Prototype-only optimisation. The primary multi-seed tables in the paper remain the no-cache results. Enable with `run_one(..., use_cache=True)`. Full cache-enabled summary is in `results/multi_seed/statistical_summary_cache.json`.
