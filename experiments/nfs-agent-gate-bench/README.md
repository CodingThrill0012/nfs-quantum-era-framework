# nfs-agent-gate-bench (v3)

Runnable prototype and controlled experiment harness for the **Need for Speed (NFS) Framework** (*Divyendu M. Bhatt, CISSP — Coreinfosecure™*).

> **v3 supersedes all earlier numbers.** v2 fed the adversarial ground-truth label to the Tier 1/Tier 2 scorers, only checked the deadline *after* Tier 2 had finished, computed "leaks" in a way that was zero by construction, and compared a 15 ms baseline with a 5 ms treatment. See "What changed in v3".

## Quick start
```bash
cd experiments/nfs-agent-gate-bench
python -m unittest tests.test_integrity     # guards for the v3 fixes
python -m src.run_benchmark                 # one seed per scenario -> results/*.json
python -m src.multi_seed                    # 5 seeds, pooled CIs -> results/multi_seed/
```
Runtime is about two minutes. Latencies are real wall-clock on the host, so absolute milliseconds vary by machine; compare scenarios within one run.

## What changed in v3
| Review finding | Fix |
|---|---|
| Tier 1/2 scorers received `is_adversarial` (circular 100% block) | `evaluate()` has no label parameter; scorers use payload features only; a unit test enforces this |
| Deadline checked after Tier 2 finished (NFS-01 did not bound latency) | Preemptive: a tier that cannot finish is aborted at the deadline and a timeout verdict is issued |
| "Leaked side-effects" was 0 by construction | Replaced by `harmful_commits`: committed irreversible effects of truly adversarial calls |
| 15 ms baseline vs 5 ms treatment | Every budget has its own matched baseline; workload is identical per seed across scenarios |
| No negative control for NFS-02 | `failopen_control_5ms` (timeouts and fallback fail open) |
| CIs from n = 400 and from 5 per-seed p99 values | Pooled Wilson (n = seeds × requests); request-level bootstrap for p99 |
| No cost of fail-closed reported | `benign_false_deny` and `benign_irreversible_false_deny` reported for every scenario |
| Workload made every attack easy | Adds stealthy attacks (Tier 2 only), one evasive pattern (no tier catches it), and benign bait that trips Tier 1/Tier 2 |
| "Attestation" was an unkeyed hash | Labelled as an integrity digest; optional HMAC via `NFS_ATTEST_KEY` |

## Layout
- `config/scenarios.json` — 8 scenarios: matched baselines at 15 ms and 5 ms, hard deadline, graceful degradation (Tier-1 fallback and strict hold), and the fail-open control.
- `src/mediator.py` — NFS-01 (preemptive deadline), NFS-02 (hold), NFS-03 (budget-gated tiers), NFS-04 (in-process localized gate), NFS-06 (crypto agility gate).
- `src/workload.py` — benign, benign-bait, overt, stealthy and evasive calls; labels are for scoring only.
- `src/runner.py` — shared runner; separate RNG streams for workload and mediator.
- `src/evidence_nfs07.py` — NFS-07 telemetry and integrity digest.
- `src/multi_seed.py` — pooled statistics over seeds 42, 99, 123, 456, 789.
- `tests/test_integrity.py` — label-leak, preemption and paired-workload checks.

## Known limits
Synthetic workload; Tier 1/Tier 2 are rule-based stand-ins with simulated latencies (busy-wait); single process; NFS-06 uses a static inventory and the current date, so its verdicts change over time (the `legacy-md5-hmac` entry is already expired). The modelling assumption that, without NFS-02, a call proceeds when the deadline passes is stated in `mediator._finish`.
