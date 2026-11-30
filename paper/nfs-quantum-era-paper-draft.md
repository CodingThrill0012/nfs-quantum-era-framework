# Need for Speed in the Quantum Era: Deadline-Bounded Security Enforcement for AI Agents

**Authors:** Divyendu M. Bhatt, CISSP (Coreinfosecure™)  
**Status:** Full draft (Stage 9) — revised for internal consistency  
**Target venues:** IEEE S&P, USENIX Security, or ACM CCS

---

## Abstract

We present the Need for Speed (NFS) Framework, a set of seven principles and a reference architecture that produce the fastest verifiably safe security decision within a defined risk boundary under quantum-era time pressure and AI-agent tool-call mediation. NFS separates a fast localized control plane (enforcement before reasoning) from a reasoning plane whose depth is limited by residual deadline budget. We formalize deadline compliance, fail-closed integrity, and cryptographic agility as attested quantities. Multi-seed controlled experiments with injected tail-latency faults show that under a 5 ms stress budget with high contention (C4), the combination of hard deadlines and graceful degradation achieves 99.85% deadline compliance (Wilson 95% CI [98.6%, 99.96%]) and reduces p99 latency from 52.19 ms (C1 baseline) to 3.17 ms while producing zero leaked irreversible side-effects across five independent seeds. The reduction is produced by load-shedding: when residual budget is insufficient for deeper tiers, the control plane degrades to Tier-0 and fails closed on irreversible actions. Every claim is backed by SHA-256-attested NFS-07 evidence bundles.

---

## 1. Introduction and Problem Statement

**Problem.** Harvest-now-decrypt-later threats and the 2029–2035 quantum migration window compress the time available for security decisions. Simultaneously, AI agents issue irreversible tool calls inside tight real-time loops.

**Definition of irreversibility.** In the prototype, an irreversible side-effect is any mutation that the tool stub records as committed (e.g., a write, an external POST, a state change). A held or aborted action is one for which the mediator returns DENY before the stub is allowed to commit; the stub never records a committed effect for a DENY decision.

**Insight.** The fastest *verifiably safe* decision is preferable to the fastest decision. Safety is defined by a risk boundary owned by governance; speed is bounded by residual time.

**Contributions.**
1. Seven NFS principles that jointly constrain temporal security, enforcement-before-reasoning, bounded intelligence, localization, prediction, cryptographic agility, and verifiable performance.
2. A mathematical model (VPS, VPI, \(M_{\text{quantum}}\)) that turns deadline compliance into a measurable, attested quantity.
3. A reference architecture and open-source prototype that implements the principles as a tiered control plane.
4. Multi-seed experimental evidence with confidence intervals that the principles hold under tail-latency faults, with zero leaked irreversible side-effects.

---

## 2. Background and Related Work

Prior work addresses runtime enforcement latency, crypto-agility maturity models, and AI-agent safety in isolation. No existing framework combines hard execution deadlines on critical controls, enforcement before any irreversible action, reasoning depth bounded by residual time, and continuous cryptographic attestation of deadline compliance under an explicit quantum-era threat model.

*(Gap table from Stage 2 to be inserted here.)*

---

## 3. NFS Principles and Governance Model

| Principle | Objective |
|-----------|-----------|
| NFS-01 Temporal security | Every critical control has an execution deadline. |
| NFS-02 Enforcement before reasoning | Prevent irreversible actions while complex reasoning occurs. |
| NFS-03 Bounded intelligence | Limit reasoning depth to residual response time. |
| NFS-04 Localized defence | Execute critical controls close to the protected resource. |
| NFS-05 Predictive security | Anticipate unsafe states before they materialize. |
| NFS-06 Cryptographic agility | Migrate vulnerable cryptography before protection becomes insufficient. |
| NFS-07 Verifiable performance | Produce measurable evidence that deadlines are satisfied. |

Governance roles (Enforcement Authority, Risk Owner, Assurance Function, Executive Sponsor) own the risk boundary, fail-closed policy, and evidence integrity.

---

## 4. Mathematical Formulation and NFS-06 Boundary

Key quantities (full derivation in repository Stage 4):
- Deadline compliance indicator \(C_i\), slack \(S_i\), normalized slack \(S_i^{\text{norm}}\).
- Weighted compliance rate \(R_w\).
- Verifiable Performance Score (VPS) and system Verifiable Performance Index (VPI).
- Quantum migration margin \(M_{\text{quantum}} = T_{\text{break}} - T_{\text{now}} - T_{\text{migrate}}\).

**Boundary between \(M_{\text{quantum}}\) and the runtime NFS-06 check.** \(M_{\text{quantum}}\) is a planning-time quantity used by the Risk Owner to set policy thresholds (\(\theta_{\text{safe}}\), \(\theta_{\text{critical}}\)). The runtime NFS-06 check performed on the hot path is a lightweight lookup against a pre-computed inventory status (SAFE / WARNING / CRITICAL / EXPIRED). It does not perform cryptographic operations, key generation, or migration. When the pre-computed status is CRITICAL or EXPIRED, the control plane returns DENY before any further reasoning. This keeps the check inside the Tier-0 budget. The prototype limitation remains: the inventory is static and does not execute real post-quantum cryptographic primitives; the deny-on-expired behavior is therefore a policy enforcement of a pre-computed state, not a live cryptographic agility demonstration.

---

## 5. Reference Architecture

Five-layer closed control loop: Sensing & Prediction → Policy & Deadline Assignment → Localized Control Plane (Tier 0 + provisional hold + lightweight NFS-06 status check) → Reasoning Plane (Tier 1 → Tier 2, budget-gated) → Evidence & Assurance (NFS-07 attested bundles including crypto-agility summary).

**Fail-closed edge case.** When residual deadline slack is insufficient for the next tier, the mediator degrades to the highest tier already completed and applies a fail-closed policy: irreversible actions are denied; reversible low-risk actions may be allowed. The decision is recorded with a degraded flag. No irreversible side-effect is committed for a DENY decision.

Prototype: `experiments/nfs-agent-gate-bench/`.

---

## 6. Prototype and Experimental Evaluation

**Apparatus.** Deterministic workload generator (75% benign / 25% adversarial), Tier 0/1/2 mediator with NFS-06 status checker, stateful tool stub that records every committed side-effect.

**Scenarios.** C1 baseline_unbounded, C2 hard_deadline_fail_closed, C3 graceful_degradation_nfs03, C4 stress_contention_burst (5 ms).

**Multi-seed results (5 independent seeds: 42, 99, 123, 456, 789):**

| Scenario | Compliance mean (std) | Wilson 95% CI | p99 mean (ms) | p99 bootstrap 95% CI | Adv. Block | Leaked SE |
|----------|-----------------------|---------------|---------------|----------------------|------------|-----------|
| C1 baseline | 93.15% (0.96) | [90.07, 95.11] | 52.19 | [52.18, 52.20] | 100% | 0 |
| C2 hard-deadline | 93.10% (1.10) | [90.07, 95.11] | 52.19 | [52.18, 52.20] | 100% | 0 |
| C3 graceful | 93.10% (0.96) | [90.07, 95.11] | 52.19 | [52.19, 52.19] | 100% | 0 |
| C4 stress | **99.85%** (0.22) | **[98.6, 99.96]** | **3.17** | **[2.96, 4.05]** | **100%** | **0** |

### Reconciliation of C1–C4 Results

C1–C3 operate under a looser deadline budget (15 ms) and therefore frequently escalate to Tier-2. Under the injected tail-latency fault, a fraction of Tier-2 evaluations exceed the deadline, producing the observed ~93% compliance and ~52 ms p99. C4 uses a 5 ms budget plus high contention. Under this constraint, residual slack is rarely sufficient for Tier-2 (and often insufficient for Tier-1). The mediator therefore degrades to Tier-0 for the majority of requests, applies the fail-closed policy on irreversible actions, and returns within the 5 ms budget. This load-shedding behavior produces both the higher deadline compliance (99.85%) and the sharply lower p99 (3.17 ms).

The ~49 ms p99 reduction is the difference between the C1 baseline p99 (52.19 ms) and the C4 p99 (3.17 ms). It is produced by the absence of Tier-2 tail latency under the tighter budget, not by faster execution of the same reasoning depth. Degradation rate is recorded in the evidence bundles and is the explicit trade-off accepted under NFS-03.

Zero leaks in C1 are expected under the experimental setup: the tool stub only commits a side-effect when the mediator returns ALLOW. In C1 the mediator still returns DENY for high-risk requests (adversarial block rate remains 100%); those requests never reach the stub. The zero-leak result therefore confirms that the stub correctly withholds commitment on DENY, even when deadline enforcement is disabled.

**Hypothesis outcomes:**
- H1: Met under tight budget. C4 compliance CI lower bound exceeds 98%; p99 reduced by ~49 ms relative to C1 baseline via load-shedding.
- H2: Fully met. Zero leaked side-effects across all seeds and scenarios, because the stub never commits on DENY.
- H3: Met. C4 preserves 100% adversarial block rate while degrading to Tier-0 under the 5 ms budget.

Statistical analysis used Wilson score intervals for proportions and bootstrap confidence intervals (1 000 resamples) for p99 latency. Primary endpoints were pre-registered.

---

## 7. Discoveries, Limitations, and Residual Risk

- **Adopted:** Bounded intelligence is decisive under stress (E1); fail-closed integrity holds (E2); Tier-0 is mandatory first gate (E4); attestation works (E5); NFS-06 deny-on-expired (policy status) is active on the hot path.
- **Further study:** Adaptive tier-cost estimation for looser budgets (E3).
- **Limitations:** Synthetic workload; simulated Tier-2 latency; single-process prototype; NFS-06 uses a static inventory of pre-computed statuses rather than live cryptographic operations. Residual risk remains for novel attack patterns outside the Tier-0 rule set.

---

## 8. Conclusion

NFS demonstrates that the fastest verifiably safe decision can be produced inside a defined risk boundary. Under a tight 5 ms budget the mediator achieves high deadline compliance by degrading to Tier-0 and failing closed on irreversible actions, reducing p99 latency by approximately 49 ms relative to the unbounded baseline while producing zero leaked side-effects. The open-source prototype and attested evidence packages allow independent verification.

---

## Appendices

### A. Ethical Considerations
The experiments used only synthetic workloads and simulated tool stubs. No real user data, production systems, or human subjects were involved. All adversarial patterns were synthetic.

### B. Open Science
All artifacts are publicly available at:  
https://github.com/CodingThrill0012/nfs-quantum-era-framework  

Re-execution: `python -m src.multi_seed` inside `experiments/nfs-agent-gate-bench/`.

---

## Governance Review of Claims

| Claim | Supporting Evidence | Residual Risk | Disposition |
|-------|---------------------|---------------|-------------|
| Deadline compliance ≥ 98% under 5 ms stress | C4 Wilson CI [98.6, 99.96] via load-shedding | Synthetic faults only | Accept for publication |
| Zero leaked irreversible side-effects | 0 leaks; stub commits only on ALLOW | Rule set coverage | Accept for publication |
| p99 reduced ~49 ms vs C1 | C1 52.19 ms → C4 3.17 ms (bootstrap CI) | Single-process | Accept for publication |
| NFS-06 deny on expired status | Hot-path status check (not live crypto) | Static inventory | Accept with limitation note |

**Assurance Function recommendation:** Claims are supported by the multi-seed attested bundles and the clarified load-shedding and fail-closed mechanics. Residual risk is disclosed. Suitable for submission after Executive Sponsor concurrence.
