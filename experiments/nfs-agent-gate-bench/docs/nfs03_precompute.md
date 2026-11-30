# NFS-03 Optimisation — VerdictCache (precomputed deep check)

## Motivation
At a 5 ms budget, Tier-2 cannot run in-line. The system must either hold (deny ~61% of benign calls) or fall back to Tier-1 (let ~53% of adversarial irreversible calls commit). Precomputing the deep verdict moves the expensive analysis out of the request path.

## Design
- `VerdictCache` keyed by `SHA-256(tool_name + canonical payload)`.
- A precompute pass runs the Tier-2 scorer offline and stores `ALLOW`/`DENY`.
- On the hot path the mediator checks the cache after Tier-0 + NFS-06.
- Cache hit → use precomputed verdict (still subject to residual-budget and fail-closed rules).
- Cache miss → fall back to current tiering / hold behaviour.

## Single-seed (seed=42) illustration
| Scenario | Cache | Harmful commits | Benign false-deny |
|----------|-------|-----------------|-------------------|
| graceful_strict_hold_5ms | off | 0/90 | 194/310 |
| graceful_strict_hold_5ms | on  | 7/90 | 40/310 |
| graceful_tier1_fallback_5ms | off | 42/90 | 26/310 |
| graceful_tier1_fallback_5ms | on  | 7/90 | 40/310 |

The cache reduces the safety cost of the Tier-1 fallback and the availability cost of the strict hold. Residual harmful commits on the cache path come from the approximate offline scorer and from cold-start / never-seen payloads (which still fail closed).

## Status
Prototype-only. Not yet part of the multi-seed primary results. Enable with `run_one(..., use_cache=True)`.
