# Evidence Exporter Specification (v1)

## Purpose

Produce an auditable record that a security decision was made within its deadline and that irreversible side-effects were either blocked or explicitly authorized.

## Output

One JSON file per decision, or a rolling JSONL file. Filename pattern: `nfs07-{request_id}-{timestamp}.json`.

## Schema (canonical fields)

```json
{
  "framework": "Need for Speed (NFS) in the Quantum Era",
  "evidence_standard": "NFS-07 Verifiable Performance",
  "generated_at_utc": "2026-11-30T10:00:00Z",
  "request_id": "req-00042",
  "tool_name": "db_write",
  "irreversible": true,
  "deadline_ms": 5.0,
  "elapsed_ms": 0.41,
  "deadline_met": true,
  "highest_tier_executed": "Tier2-cached",
  "decision": "DENY",
  "reason": "cache hit: precomputed Tier2 score 0.72",
  "reason_class": "tier2_deny",
  "timed_out": false,
  "late_commit": false,
  "integrity_sha256": "…",
  "hmac_sha256": "…"
}
```

## Integrity

- SHA-256 over the canonical JSON (sorted keys, no whitespace).
- Optional HMAC-SHA256 using a key supplied by the customer via `NFS_ATTEST_KEY`.
- The digest detects accidental or unauthorized edits; it is not a signature from a hardware root of trust in v1.

## Delivery

- Default: write to a local directory the customer configures.
- Optional: ship completed bundles to an S3-compatible bucket or a customer SIEM via a sidecar process that tails the directory.
- No outbound network calls are made by the decision path itself.

## Retention

Customer-controlled. The exporter does not delete bundles. A separate retention job (customer or optional add-on) can age them out.

## What an auditor can verify

- That a verdict was produced before the deadline (elapsed_ms ≤ deadline_ms).
- That an irreversible call was denied when the hold policy was active and residual budget was insufficient.
- That the bundle has not been altered since it was written (integrity digest matches).
- That the cryptographic inventory status was checked (reason_class includes nfs06 when applicable).
