# nfs-agent-gate-bench

Runnable prototype and controlled experiment harness for the **Need for Speed (NFS) Framework** (*Divyendu M. Bhatt, CISSP — Coreinfosecure™*).

## Quick Start
```bash
cd nfs-agent-gate-bench
python -m src.run_benchmark
```

## Included Artifacts
- `config/scenarios.json` — Experiment definitions (Baseline, Hard-Deadline Fail-Closed, Graceful Degradation NFS-03, Stress Contention).
- `src/mediator.py` — Localhost runtime mediator (`NFS-01` deadlines, `NFS-02` enforcement before reasoning, `NFS-03` tiered bounded intelligence, `NFS-04` localized defense).
- `src/tools_stub.py` — Stateful tool stub with side-effect ledger proving zero leaked irreversible actions.
- `src/workload.py` — Deterministic generator of benign and adversarial AI agent tool calls.
- `src/evidence_nfs07.py` — `NFS-07` latency percentile calculator and SHA-256 attested evidence bundle generator.
- `docs/stage6_experimentation.md` — Stage 6 Controlled Experimentation protocol.
- `docs/stage7_evidence_validation.md` — Stage 7 Evidence and Validation criteria.
