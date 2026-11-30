# Stage 8 — Discovery / Eureka Assessment

**Principal Investigator:** Divyendu M. Bhatt, CISSP  
**Affiliation:** Coreinfosecure™ | Secure Today, Future Ready  
**Date:** 30 November 2026  
**Source of Observations:** Controlled experiments executed with `nfs-agent-gate-bench` (Stages 6–7)

## Process
After validation of the pre-registered hypotheses, all quantitative results and qualitative observations were reviewed for unexpected findings that strengthen, refine, or challenge the seven NFS principles. Each discovery is recorded with its impact, disposition, and governance decision.

## Eureka Register

| ID | Observation | Impact on Principles | Disposition (Adopt / Reject / Further Study) | Governance Decision |
|----|-------------|----------------------|-----------------------------------------------|---------------------|
| **E1** | Under the 5 ms stress/contention scenario (C4), enabling NFS-03 graceful degradation produced **100% deadline compliance** and **100% adversarial block rate** with **0% benign false positives**, while degrading 42.5% of requests. Unbounded baseline (C1) showed p99 latency of ~52 ms. | Strongly confirms **NFS-01 + NFS-03**. Bounded intelligence is the decisive control for meeting hard deadlines under tail-latency faults. | **Adopt** | Architecture and Stage 4 math retained. Degradation path is a first-class control, not a fallback. |
| **E2** | Across all deadline-enforcing scenarios, `nfs02_leaked_side_effects = 0` and fail-closed safety = 100%. No irreversible action was committed on DENY or expired decisions. | Fully validates **NFS-02** (enforcement before reasoning + provisional hold). The side-effect ledger provides the required evidence. | **Adopt** | Evidence integrity requirement in Stage 7 confirmed as necessary and sufficient. |
| **E3** | At the looser 15 ms budget (C2/C3), graceful degradation did **not** improve p99 versus hard-deadline fail-closed. Both remained ~94.5% compliant because the injected +40–45 ms Tier-2 tail spikes still exceeded the remaining budget after Tier 0/1. | Refines **NFS-03**. Degradation is only effective when the remaining budget is large enough relative to the expected cost of the next tier. The current threshold logic needs a tighter coupling to measured tier cost. | **Further Study** | Update the Stage 4 remaining-budget check and Stage 5 mediator to use adaptive tier-cost estimates rather than static `tier*_est_ms`. |
| **E4** | Tier-0 deterministic rules alone blocked 100% of the adversarial patterns in the stress scenario (highest_tier = Tier0 for all blocked adversarial calls). Tier-1 and Tier-2 were never reached for clear rule matches. | Reinforces **NFS-02** and **NFS-04**. The fast localized control plane is sufficient for known-bad patterns and must always run first. | **Adopt** | Keep Tier-0 as the mandatory first gate in the reference architecture. |
| **E5** | Evidence bundles are cryptographically attested (SHA-256 over canonical summary). Independent recomputation of the digest matches, satisfying the Stage 7 audit procedure. | Confirms **NFS-07**. The attestation mechanism produces the measurable evidence required by the principle. | **Adopt** | Retain the current evidence schema. Extend it in future work with a signed timestamp or external notary for stronger non-repudiation. |

## Summary Disposition
- **Adopted**: E1, E2, E4, E5 — strengthen the core claims of NFS-01, NFS-02, NFS-04, and NFS-07.
- **Further Study**: E3 — adaptive remaining-budget calculation is a concrete refinement for the next prototype iteration.
- No principle is rejected. The results support the original claim: *the fastest verifiably safe decision within a defined risk boundary*.

## Recommended Next Actions
1. Update the Stage 5 mediator to replace static `tier*_est_ms` with a short-term moving average of observed tier latency (addresses E3).
2. Record this Eureka Register in the master research notebook.
3. Proceed to Stage 9 (scientific publication) with the quantitative results and the adopted discoveries as the empirical foundation.

## Governance Role
The Executive Sponsor decides the disposition of each discovery. Adopted items update the architecture or mathematical model; rejected items are archived with rationale. All dispositions above are proposed for Sponsor review.
