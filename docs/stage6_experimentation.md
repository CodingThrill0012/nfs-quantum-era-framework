# Stage 6 - Controlled Experimentation Protocol

## Objective
Validate the falsifiable hypotheses (Stage 3) using the Stage 5 architecture and prototype under controlled conditions.

## Workloads
1. AI-agent tool-call mediation: representative irreversible actions (file write, network egress, state change) under varying residual time budgets.
2. Crypto-agility margin tracking: synthetic and real CBOM extracts with known T_secrecy and T_migrate values.

## Measurement Harness
- Record L_i, C_i, S_i, e_i for every mediated action.
- Compute R_w, VPS_i, VPI, M_quantum, and control-plane overhead in real time.
- Independent observer (Assurance Function role) verifies evidence completeness.

## Stop Conditions
- Any critical control exceeds 5% deadline overhead for more than 5% of runs.
- Evidence completeness falls below 0.98.
- Safety invariant violation (irreversible action permitted before control-plane gate).

## Success Criteria (pre-registered)
- H2: enforcer overhead < 5% of D_i and utility drop < 10%.
- H7: VPI >= 0.90 and evidence completeness >= 0.98.
- Positive M_quantum maintained for all high-value test assets.

## Governance
Experiment protocol approved by Enforcement Authority and Risk Owner before execution. All raw evidence is immutable.
