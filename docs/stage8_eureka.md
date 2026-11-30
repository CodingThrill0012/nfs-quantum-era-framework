# Stage 8 — Discovery / Eureka Register (Revised)

## Observations

| ID | Observation | Disposition | Notes |
|----|-------------|-------------|-------|
| E1 | Bounded intelligence is decisive under stress | Adopt | C4 achieves 99.85% compliance by degrading to Tier-0 under 5 ms budget (load-shedding) |
| E2 | Fail-closed integrity holds | Adopt | Zero leaked side-effects because stub commits only on ALLOW |
| E3 | Static tier-cost estimates do not help under loose budgets | Further Study | Adaptive remaining-budget calculation needed |
| E4 | Tier-0 is a mandatory first gate | Adopt | Deterministic checks and NFS-06 status check run before any irreversible commitment |
| E5 | Attestation works | Adopt | SHA-256 NFS-07 bundles produced for every run |

## Clarifications added in revision
- C1–C3 ~93% compliance and ~52 ms p99 are produced by Tier-2 escalation under the injected tail-latency fault.
- C4 ~99.85% compliance and ~3.17 ms p99 are produced by load-shedding to Tier-0 under the 5 ms budget.
- The ~49 ms p99 reduction is measured as C1 p99 (52.19 ms) minus C4 p99 (3.17 ms).
- NFS-06 hot-path check is a lightweight status lookup against a pre-computed inventory, not a live cryptographic operation.

## Governance linkage
Assurance Function accepts the revised claim dispositions in the paper draft. Executive Sponsor concurrence still required for final submission.
