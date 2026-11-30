# Stage 9 - Scientific Publication Outline (Revised)

## Target Venues
Primary: IEEE Symposium on Security and Privacy, USENIX Security, or ACM CCS (systems/security track).
Secondary: Workshop on AI Agent Security or Post-Quantum Cryptography venues.

## Paper Structure
1. Introduction and Problem Statement (Stage 1) — includes definition of irreversibility
2. Related Work and Novelty (Stage 2)
3. NFS Principles and Governance Model
4. Mathematical Formulation and NFS-06 Boundary (Stage 4)
5. Reference Architecture (Stage 5) — includes fail-closed edge case
6. Prototype and Experimental Evaluation (Stages 5-7) — includes C1–C4 reconciliation via load-shedding
7. Results, Discoveries, and Limitations (Stages 7-8)
8. Conclusion and Future Work

## Claims Discipline
Every speed or safety claim must cite a specific metric and evidence package. Residual risk is disclosed. In particular:
- C4 compliance and p99 claims must reference load-shedding to Tier-0 under the 5 ms budget.
- The ~49 ms p99 reduction is measured against the C1 baseline.
- NFS-06 claims must state that the hot-path check is a lightweight status lookup, not a live cryptographic operation.

## Governance Clearance
Publication draft reviewed by Assurance Function and Executive Sponsor for accuracy and IP considerations before submission. Revised claim dispositions are recorded in the paper draft.
