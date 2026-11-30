# Stage 8 — Discovery / Eureka Register (v3)

## Observations

| ID | Observation | Disposition | Notes |
|----|-------------|-------------|-------|
| E1 | Preemption, not estimate-based degradation, is what bounds latency | Adopt | C4 (5 ms unbounded) compliance 32%; C5 (preemptive) 99.6% |
| E2 | A strict hold is the only fallback that prevents harmful commits | Adopt | C5/C7: 0/479; C6 tier1-fallback: 252/479 ≈ fail-open |
| E3 | At 5 ms the system faces a forced safety-availability trade-off | Adopt | Strict hold → ~61% benign false-deny; Tier-1 fallback → ~53% harmful commits |
| E4 | NFS-03 does not improve on a hard deadline under tail-latency faults | Further study | C3 matches C2 on harmful commits; estimate-based gating cannot see spikes |
| E5 | NFS-06 inventory gate is active on the hot path | Adopt | `check(tool_name)` denies tools using CRITICAL/EXPIRED primitives before deeper tiers |
| E6 | Zero leaks by construction was an artifact of the previous metric | Adopt | Replaced by harmful_commits (committed irreversible effects of true adversaries) |

## Key insight
The practical lever for making a 5 ms budget usable is to make the deep check cheaper (or precompute Tier-2 verdicts), not to relax the hold. Relaxing the hold re-introduces harmful commits at the same rate as a fail-open control.

## Governance linkage
Assurance Function accepts claims 1, 2 and 5 within stated limits. Claims 3 and 4 are reported as negative results. Executive Sponsor concurrence required for final submission.
