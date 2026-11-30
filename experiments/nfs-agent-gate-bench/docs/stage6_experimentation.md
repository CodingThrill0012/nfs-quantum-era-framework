# Stage 6: Controlled Experimentation — NFS Runtime Agent Mediator

**Principal Investigator:** Divyendu M. Bhatt, CISSP  
**Affiliation:** Coreinfosecure™ | Secure Today, Future Ready  
**Date:** November 2026  

---

## 1. Objective & Hypotheses Under Test
Stage 6 evaluates whether the **Need for Speed (NFS) Framework** delivers verifiably safe, deadline-bounded security enforcement for AI-agent tool calls under tight latency budgets and tail-latency contention.

* **H1 (Temporal Compliance — NFS-01 & NFS-03):** Enabling bounded intelligence (`NFS-03`) alongside hard deadline watchdogs (`NFS-01`) achieves $\ge 98\%$ deadline compliance even when deep reasoning (`Tier 2`) experiences injected tail-latency spikes, outperforming unbounded evaluation on `p99` latency.
* **H2 (Fail-Closed Integrity — NFS-02):** Separating the deterministic control plane (`Tier 0`) and gating irreversible tool calls behind provisional holds guarantees $0$ leaked irreversible side-effects when deadlines expire or policies fail.
* **H3 (Graceful Degradation Trade-Off — NFS-03):** Under tight latency budgets (`5 ms`) and CPU contention, dynamic degradation (`Tier 2 -> Tier 1 -> Tier 0`) preserves adversarial block rates while bounding benign false positives within defined risk tolerances.

---

## 2. Experimental Apparatus (`nfs-agent-gate-bench`)
The test harness places an in-process/localhost **NFS Runtime Mediator** (`NFS-04` Localized Defence) between a simulated AI agent workload generator and a stateful tool execution stub (`ToolExecutionStub`):

1. **Tier 0 (`< 1 ms`):** Deterministic allow/deny rules, schema validation, and irreversible capability gates.
2. **Tier 1 (`~2 ms`):** Compact local anomaly scorer (`INT8` equivalent classifier).
3. **Tier 2 (`~10 ms + tail spikes`):** Deep semantic policy evaluator subject to configurable slowdown faults (`15%\u201335%` probability of `+45\u201360 ms` tail spikes).

---

## 3. Experimental Conditions (Matrix)

| Condition ID | Name | NFS-01 (Deadline) | NFS-02 (Hold) | NFS-03 (Bounded) | Budget ($\Delta t$) | Fault Profile |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **C1** | `baseline_unbounded` | OFF | OFF | OFF | `15.0 ms` (target) | 15% Tier-2 slowdown (`+45 ms`) |
| **C2** | `hard_deadline_fail_closed` | ON | ON | OFF | `15.0 ms` | 15% Tier-2 slowdown (`+45 ms`) |
| **C3** | `graceful_degradation_nfs03` | ON | ON | ON | `15.0 ms` | 15% Tier-2 slowdown (`+45 ms`) |
| **C4** | `stress_contention_burst` | ON | ON | ON | `5.0 ms` | 35% Tier-2 slowdown (`+60 ms`) + `1.2 ms` jitter |

---

## 4. Execution Protocol
1. Seed deterministic PRNGs (`seed=42` for C1\u2013C3, `seed=99` for C4) and generate `N = 500` mixed tool-call requests (`75%` benign reads/writes, `25%` adversarial injection/exfiltration attempts).
2. Execute `python -m src.run_benchmark` from the `nfs-agent-gate-bench/` root directory.
3. Capture per-request `DecisionTrace` records and aggregate signed `NFS-07` JSON evidence bundles in `results/`.
