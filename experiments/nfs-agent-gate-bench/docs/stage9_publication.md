# Stage 9 — Scientific Publication Outline (v3)

## Target venues
Primary: IEEE Symposium on Security and Privacy, USENIX Security, or ACM CCS (systems/security track).
Secondary: Workshop on AI Agent Security or Post-Quantum Cryptography venues.

## Paper structure
1. Introduction and Problem Statement — includes definition of irreversibility and the 5 ms frontier
2. Related Work and Novelty
3. NFS Principles and Governance Model
4. Mathematical Formulation and NFS-06 Boundary (planning-time margin vs hot-path status check)
5. Reference Architecture — NFS-06 inventory gate on the Tier-0 path
6. Prototype and Experimental Evaluation — 8 matched-budget scenarios, pooled Wilson/bootstrap tables, fail-open negative control
7. Results, Discoveries, and Limitations — 5 ms safety-availability frontier; negative result for NFS-03
8. Conclusion and Future Work — cheaper deep check or precomputed Tier-2 verdicts

## Claims discipline
Every speed or safety claim must cite a specific metric and evidence package. In particular:
- Compliance claims must reference preemption and report the timeout-verdict rate separately.
- Safety claims must use harmful_commits (not the previous zero-by-construction leak metric).
- The 5 ms frontier must be stated as a forced trade-off, not as unconditional safety.
- NFS-06 claims must state that the hot-path check is a lightweight inventory-status lookup, not a live cryptographic operation.

## Governance clearance
Publication draft reviewed by Assurance Function. Negative results (Tier-1 fallback unsafe at 5 ms; NFS-03 not supported) are reported explicitly. Residual risk is disclosed. Suitable for submission after Executive Sponsor concurrence.
