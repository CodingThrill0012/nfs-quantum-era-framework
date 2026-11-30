# Stage 7 — Evidence and Validation (v3)

## Evidence standard
Every run produces an NFS-07 evidence bundle containing:
- Latency percentiles (p50/p95/p99) and deadline-compliance rate
- Timeout-verdict rate and late-commit count
- Harmful-commits count (committed irreversible effects of truly adversarial calls)
- Benign false-deny and benign-irreversible false-deny rates
- Tier distribution and deny-reason counts (including `nfs06`)
- SHA-256 integrity digest over the summary (optional HMAC via `NFS_ATTEST_KEY`)

## Validation of primary claims
| Claim | Evidence | Disposition |
|-------|----------|-------------|
| Preemption bounds verdict latency to the budget | C2/C5 compliance ≥ 99.6% (lower CI bound ≥ 99.21%) vs matched baselines 87.4% / 32.3% | Supported |
| Strict hold prevents harmful commits | C5/C7: 0/479 harmful commits (upper 95% bound 0.8%) vs C8 fail-open 251/479 | Supported (with availability cost) |
| Tier-1 fallback is safe at 5 ms | C6: 252/479 harmful commits ≈ C8 fail-open | **Rejected** |
| NFS-03 improves on hard deadline at 15 ms | C3 vs C2: identical harmful commits (38/479) | **Not supported** |
| NFS-06 inventory gate denies expired primitives | Code path `crypto.check(tool_name)` + static inventory; `legacy-md5-hmac` expired | Supported (static inventory) |

## Residual risk
- Synthetic workload; Tier-1/Tier-2 are rule-based stand-ins with simulated latencies.
- One evasive pattern is outside every tier’s rule set.
- NFS-06 uses a static inventory and the current date.
- Single-process prototype.

## Re-execution
```bash
cd experiments/nfs-agent-gate-bench
python -m unittest tests.test_integrity
python -m src.multi_seed
```
