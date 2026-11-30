"""Single-seed run of every scenario in config/scenarios.json; writes NFS-07 bundles."""

import json
from pathlib import Path

from src.evidence_nfs07 import write_evidence_bundle
from src.runner import run_scenario


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    config_path = root / "config" / "scenarios.json"
    results_dir = root / "results"
    results_dir.mkdir(exist_ok=True)

    cfg = json.loads(config_path.read_text())
    for scenario in cfg["scenarios"]:
        seed = int(scenario.get("seed", 42))
        traces, env = run_scenario(scenario, seed)
        out = results_dir / f"{scenario['name']}_nfs07.json"
        write_evidence_bundle(traces, env, scenario, out)
        print(f"Wrote {out}  ({len(traces)} traces)")


if __name__ == "__main__":
    main()
