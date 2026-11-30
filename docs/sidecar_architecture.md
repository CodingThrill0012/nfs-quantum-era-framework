# Sidecar Architecture (v1)

## Placement

```
Agent process
    │
    ▼
NFS Sidecar (in-process library or localhost sidecar)
    │
    ├── Tier-0 rules + NFS-06 inventory check
    ├── VerdictCache lookup (optional)
    ├── Budget-gated Tier-1 / Tier-2 (or customer scorer)
    ├── Fail-closed hold on irreversible calls
    └── Evidence writer
    │
    ▼
Tool / downstream system
```

## Process model

- **In-process (preferred for lowest latency):** Python package imported by the agent. Shared memory, no network hop.
- **Sidecar process:** Separate binary on the same host, Unix domain socket or shared memory. Used when the agent is not Python or when isolation is required.

## Hot path (target < 1 ms when cache hits)

1. Receive tool call (tool_name, payload, irreversible flag).
2. NFS-06 check: `CryptoAgilityChecker.check(tool_name)`. Deny if CRITICAL/EXPIRED.
3. Cache lookup. On hit, return cached verdict.
4. If residual budget allows, run Tier-1 (or customer scorer).
5. If irreversible and residual budget insufficient for deeper check, hold (DENY) when fail-closed is on.
6. Emit evidence bundle asynchronously (does not block the return path).

## Evidence bundle (NFS-07)

Written as one JSON object per decision (or batched):

- request_id, tool_name, irreversible, deadline_ms, elapsed_ms, deadline_met
- decision, reason, reason_class, highest_tier_executed, timed_out, late_commit
- integrity_sha256 over the canonical summary
- optional hmac_sha256 (customer key via environment variable)

Bundles are written to a local directory or shipped to an object store the customer controls. No telemetry leaves the customer environment by default.

## Policy file (example)

```yaml
deadline_ms: 5.0
fail_closed_hold: true
graceful_degradation: true
fallback_policy: hold_irreversible   # or tier1_threshold
crypto_inventory: /etc/nfs/crypto_inventory.json
evidence_dir: /var/log/nfs/evidence
attest_key_env: NFS_ATTEST_KEY
```

## Failure modes

- Sidecar crash → fail closed on irreversible calls (configurable).
- Evidence writer lag → decision still returned; bundle is eventually consistent.
- Cache miss under tight deadline → hold (if fail-closed) or Tier-1 fallback (if configured).

## Security notes

- The sidecar never receives the ground-truth adversarial label.
- Decision tokens are SHA-256 truncated; they are not signatures unless the customer enables HMAC.
- Crypto inventory is read-only on the hot path; updates are pushed out-of-band.
