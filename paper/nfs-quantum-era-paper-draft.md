# Need for Speed in the Quantum Era: Deadline-Bounded Security Enforcement for AI Agents

**Authors:** Divyendu M. Bhatt, CISSP (Coreinfosecure™)  
**Status:** Peer Review Draft v3  
**Target venues:** IEEE S&P, USENIX Security, or ACM CCS

---

## Abstract

We present the Need for Speed (NFS) Framework, a set of seven principles and a reference architecture for producing the fastest verifiably safe security decision within a defined risk boundary under quantum-era time pressure and AI-agent tool-call mediation. NFS separates a fast localized control plane (enforcement before reasoning) from a reasoning plane whose depth is limited by residual deadline budget. We formalize deadline compliance and cryptographic migration margin as measurable quantities. We evaluate a prototype in eight scenarios over five seeds (2,000 requests per scenario) with injected tail-latency faults and matched-budget baselines. Preemptive deadlines bring compliance to 99.6–100% at both 15 ms and 5 ms budgets, against 87.4% and 32.3% for unbounded baselines, but the security and availability cost depends on the fallback policy. At 5 ms, a Tier-1 threshold fallback lets 52.0% of adversarial irreversible calls commit, no better than a fail-open control (52.6%), while a strict hold commits none and denies 60.7% of benign calls. At 15 ms, preemption lowers harmful commits from 21.7% to 7.9% and raises benign false-denies from 9.7% to 21.9%. All results come from a synthetic, rule-based prototype and are reported with their limits.

---

## 1. Problem Statement

Two pressures converge on security decision systems:
- Harvest-now-decrypt-later threats and the 2029–2035 quantum migration window compress the time available for security decisions.
- AI agents issue irreversible tool calls (file writes, network egress, state changes) inside tight real-time loops.

Existing approaches either sacrifice verifiability for speed or allow complex reasoning to overrun deadlines. NFS addresses this by requiring that every critical control has an execution deadline, that irreversible actions are prevented while reasoning occurs, and that the system produces measurable evidence that deadlines were satisfied.

---

## 2. NFS Principles

| Principle | Objective |
|-----------|-----------|
| NFS-01 Temporal security | Every critical control has an execution deadline. |
| NFS-02 Enforcement before reasoning | Prevent irreversible actions while complex reasoning occurs. |
| NFS-03 Bounded intelligence | Limit reasoning depth to residual response time. |
| NFS-04 Localized defence | Execute critical controls close to the protected resource. |
| NFS-05 Predictive security | Anticipate unsafe states before they materialize. |
| NFS-06 Cryptographic agility | Migrate vulnerable cryptography before protection becomes insufficient. |
| NFS-07 Verifiable performance | Produce measurable evidence that deadlines are satisfied. |

NFS does not advocate unconditional speed. It advocates the fastest verifiably safe decision within a defined risk boundary owned by governance.

---

## 3. Contributions

- Seven NFS principles that jointly constrain temporal security, enforcement-before-reasoning, bounded intelligence, localization, prediction, cryptographic agility, and verifiable performance.
- A compliance and migration-margin model (C_i, slack, R_w, M_quantum) that turns deadline compliance into a measurable quantity.
- A reference architecture and open-source prototype implementing the principles as a tiered control plane.
- Multi-seed experimental evidence with pooled confidence intervals, matched-budget baselines and a fail-open negative control that quantifies the security and availability cost of deadline enforcement.

---

## 4. Mathematical Formulation

Key quantities (the VPS and VPI scores are not evaluated in this paper and are not defined in the released artifacts):
- Deadline compliance indicator C_i = 1 if the verdict is delivered within deadline D_i, slack S_i = D_i − t_i, and normalized slack S_i^norm = S_i / D_i.
- Weighted compliance rate R_w = Σ w_i C_i / Σ w_i.
- Quantum migration margin M_quantum = T_break - T_now - T_migrate.

---

## 5. Reference Architecture

Five-layer closed control loop:
- Sensing & Prediction
- Policy & Deadline Assignment
- Localized Control Plane (Tier 0 deterministic + provisional hold + NFS-06 check)
- Reasoning Plane (Tier 1 compact scorer → Tier 2 deep reasoning, budget-gated)
- Evidence & Assurance (NFS-07 evidence bundles with SHA-256 integrity digests, including a cryptographic agility summary)

Prototype: experiments/nfs-agent-gate-bench/ in the public repository.

---

## 6. Experimental Evaluation

### 6.1 Apparatus and Scenarios

A deterministic workload generator (75% benign / 25% adversarial) draws from benign calls, benign calls that trip a shallow scorer or a strict allowlist, overt attacks, stealthy attacks that only the deep tier can see, and one evasive pattern no tier is designed to catch. The Tier 0/1/2 mediator with NFS-06 checker scores payload features only and never receives the ground-truth label. A stateful tool stub records every committed side-effect. Each of five seeds (42, 99, 123, 456, 789) yields an identical 400-request workload in every scenario, giving 2,000 paired requests per scenario. All scenarios share one fault profile (±1.2 ms jitter; 20% chance of a 40 ms Tier-2 spike). Eight scenarios, each budget with its own baseline:

- C1 baseline_unbounded_15ms; C4 baseline_unbounded_5ms (NFS-01/02/03 off; a verdict after the deadline is late and the call has already proceeded)
- C2 hard_deadline_fail_closed_15ms; C5 hard_deadline_fail_closed_5ms (NFS-01+02: tiers are preempted at the deadline and timeouts fail closed on irreversible calls)
- C3 graceful_degradation_15ms (NFS-01+02+03, Tier-1 threshold fallback)
- C6 graceful_tier1_fallback_5ms (NFS-01+02+03, Tier-1 threshold fallback); C7 graceful_strict_hold_5ms (as C6, but every irreversible call that needs Tier 2 is held)
- C8 failopen_control_5ms (negative control for NFS-02: preemption and degradation on, timeouts and fallback fail open)

### 6.2 Multi-Seed Results (5 seeds, 2,000 requests per scenario)

**Table 1. Deadline compliance and latency.** Compliance and timeouts are pooled over 2,000 requests per scenario.

| Scenario | Budget | Deadline compliance (Wilson 95% CI) | Timeout verdicts | p99 ms (bootstrap 95% CI) |
|----------|--------|-------------------------------------|------------------|---------------------------|
| C1 Baseline, unbounded | 15 ms | 87.40% [85.87, 88.78] | 0.00% | 53.89 [53.79, 53.93] |
| C2 Hard deadline + hold | 15 ms | 99.70% [99.35, 99.86] | 13.65% | 14.87 [14.86, 14.87] |
| C3 Graceful degradation | 15 ms | 100.00% [99.81, 100.00] | 13.20% | 14.86 [14.86, 14.86] |
| C4 Baseline, unbounded | 5 ms | 32.30% [30.29, 34.38] | 0.00% | 53.92 [53.81, 53.98] |
| C5 Hard deadline + hold | 5 ms | 99.60% [99.21, 99.80] | 67.70% | 4.88 [4.87, 4.90] |
| C6 Graceful, Tier-1 fallback | 5 ms | 99.90% [99.64, 99.97] | 0.00% | 3.03 [2.98, 3.35] |
| C7 Graceful, strict hold | 5 ms | 100.00% [99.81, 100.00] | 0.00% | 3.02 [3.00, 3.07] |
| C8 Fail-open control (no hold) | 5 ms | 99.80% [99.49, 99.92] | 0.00% | 3.24 [3.02, 3.81] |

**Table 2. Security and availability cost.** Harmful commits are committed irreversible effects of truly adversarial calls (denominator: 479 adversarial irreversible calls). Benign false-deny is the share of benign calls denied.

| Scenario | Adversarial blocked | Harmful commits k/n (Wilson 95% CI) | Benign false-deny (Wilson 95% CI) | Benign irrev. denied |
|----------|---------------------|-------------------------------------|-----------------------------------|----------------------|
| C1 Baseline, unbounded | 78.29% | 104/479 = 21.71% [18.25, 25.62] | 9.73% [8.34, 11.32] | 16.03% |
| C2 Hard deadline + hold | 92.07% | 38/479 = 7.93% [5.83, 10.70] | 21.89% [19.89, 24.04] | 36.08% |
| C3 Graceful degradation | 92.07% | 38/479 = 7.93% [5.83, 10.70] | 21.50% [19.51, 23.63] | 35.43% |
| C4 Baseline, unbounded | 30.06% | 335/479 = 69.94% [65.69, 73.87] | 0.00% [0.00, 0.25] | 0.00% |
| C5 Hard deadline + hold | 100.00% | 0/479 = 0.00% [0.00, 0.80] | 60.68% [58.21, 63.11] | 100.00% |
| C6 Graceful, Tier-1 fallback | 48.02% | 249/479 = 51.98% [47.51, 56.42] | 9.34% [7.97, 10.90] | 15.38% |
| C7 Graceful, strict hold | 100.00% | 0/479 = 0.00% [0.00, 0.80] | 60.68% [58.21, 63.11] | 100.00% |
| C8 Fail-open control (no hold) | 47.39% | 252/479 = 52.61% [48.13, 57.04] | 9.07% [7.73, 10.62] | 14.95% |

Statistical methods: proportions are pooled over all seeds and reported with Wilson 95% intervals. p99 is computed on the pooled latencies, with a 95% interval from a request-level bootstrap (1,000 resamples). A verdict delivered by a timeout counts as compliant, so timeout verdicts are reported separately. The scenario set and metrics are fixed in config/scenarios.json; they were not pre-registered with an external registry. Latencies are wall-clock measurements of simulated work and vary by host.

### 6.3 Hypothesis Outcomes

- H1 (NFS-01, preemptive deadline): Supported. Compliance exceeds 99% at both budgets (lower CI bound 99.35% at 15 ms in C2 and 99.21% at 5 ms in C5). It is achieved by construction: 13.65% (C2) and 67.70% (C5) of verdicts are timeout verdicts, and p99 falls from 53.9 ms to 14.9 ms (15 ms) and to 4.9 ms (5 ms).
- H2 (NFS-02, fail-closed hold): Supported only for a strict hold. C5 and C7 commit 0/479 harmful calls (upper 95% bound 0.8%) against 252/479 in the fail-open control (C8). The Tier-1 threshold fallback (C6) commits 249/479, so the hold does not help when the fallback itself allows. The cost is 60.68% of benign calls denied.
- H3 (NFS-03, bounded intelligence): Not supported as stated. At 5 ms the Tier-1 fallback blocks 48.02% of adversarial calls against 100% for the strict hold. At 15 ms C3 matches C2 on harmful commits (38/479), because estimate-based gating cannot anticipate tail spikes. The remaining 38 are the evasive pattern, which no tier detects.

---

## 7. Discoveries, Limitations, and Residual Risk

**Adopted:** Preemption, not estimate-based degradation, is what bounds latency; a strict hold is the only fallback that prevented harmful commits; Tier 0 with the NFS-06 gate is a mandatory first gate; matched-budget baselines are required for any speed claim.

**Further study:** A cheaper deep check or precomputed Tier-2 verdicts, so that a 5 ms budget no longer forces a choice between about 52% harmful commits and about 61% benign false-denies; an asynchronous or human approval path for held calls; adaptive tier-cost estimation.

**Limitations:** Synthetic workload; Tier 1 and Tier 2 are rule-based stand-ins with simulated latencies, so absolute p99 values largely reflect configured costs and the deadline; single-process prototype; the workload includes an evasive pattern that no tier detects, so residual risk remains for novel attacks; the model assumes that without NFS-02 a call proceeds when the deadline passes; NFS-06 uses a static inventory and the current date, and one inventory entry is already expired.

---

## 8. Governance Review of Claims

| Claim | Supporting evidence | Residual risk | Disposition |
|-------|---------------------|---------------|-------------|
| Preemption bounds verdict latency to the budget | Compliance 99.60–100% in C2, C3, C5–C8 (lower CI bounds ≥ 99.21%) vs 87.40% (C1) and 32.30% (C4) for matched unbounded baselines | Timeout verdicts: 13.65% at 15 ms (C2); 67.70% at 5 ms without degradation (C5) | Accept |
| A strict hold on irreversible calls prevents harmful commits | C5 and C7: 0/479 harmful commits (95% upper bound 0.8%) vs 252/479 in the fail-open control (C8) | 60.68% of benign calls denied at 5 ms (C5, C7); synthetic, single-process | Accept with note |
| A Tier-1 threshold fallback is safe at 5 ms | C6: 249/479 harmful commits and 48.02% adversarial blocked, indistinguishable from the fail-open control (C8) | Stealthy attacks are only visible to Tier 2 | Reject |
| NFS-03 improves on a hard deadline at 15 ms | C3 vs C2: identical harmful commits (38/479); compliance 100.00% vs 99.70% | Estimate-based gating cannot see tail-latency spikes | Not supported |
| NFS-06 deny on expired primitive | Code path and static inventory | Not real cryptography; verdicts depend on the current date | Accept with note |

**Assurance Function recommendation:** Claims 1, 2 and 5 are supported within the stated limits. Claims 3 and 4 are not supported and are reported as negative results. Suitable for submission after Executive Sponsor concurrence.

---

## 9. Conclusion

NFS shows that a verdict can be bounded to a deadline by preemption, and that a strict hold on irreversible calls prevents harmful commits. It also shows that this guarantee has a price: at a 5 ms budget, deep analysis does not fit, so the system either lets about half of adversarial irreversible calls commit or denies about 61% of benign calls. The practical lever is making the deep check cheaper, not relaxing the hold. The open-source prototype and evidence bundles allow independent re-execution.

---

## Appendix A. Ethical Considerations

The experiments used only synthetic workloads and simulated tool stubs. No real user data, production systems, or human subjects were involved. All adversarial patterns were synthetic and contained no real exploits.

## Appendix B. Open Science

All artifacts, multi-seed results, and evidence bundles are publicly available at:

https://github.com/CodingThrill0012/nfs-quantum-era-framework

Re-execution: python -m unittest tests.test_integrity, then python -m src.multi_seed, inside experiments/nfs-agent-gate-bench/ (about two minutes).

## Appendix C. Citation

Bhatt, D. M. (2026). Need for Speed in the Quantum Era: Deadline-Bounded Security Enforcement for AI Agents. Coreinfosecure™.
