# NFS Sidecar — First Paid Offering

**Product:** Deadline-Bounded Security Sidecar for AI Agents  
**Vertical focus:** Pharmaceutical R&D and regulated finance (teams with active agent pilots)  
**Status:** Design package for design-partner outreach  
**Author:** Divyendu M. Bhatt, CISSP — Coreinfosecure™

## Problem

Teams running AI agents that can write files, call internal APIs, or change state face two constraints at once:

- A hard latency budget (often single-digit to low tens of milliseconds) on the tool-call path.
- An audit requirement that every irreversible action was either blocked or explicitly authorized before it committed.

Existing guardrails either (a) let the call proceed while a slow model reasons, or (b) block everything until reasoning finishes. Both are expensive in regulated environments.

## Offer

A hardened in-process or co-located sidecar that:

1. Sits on the tool-call path.
2. Enforces a declared deadline (NFS-01).
3. Holds irreversible actions while reasoning is in flight (NFS-02).
4. Limits reasoning depth to residual budget (NFS-03).
5. Runs a lightweight cryptographic-inventory check on the hot path (NFS-06).
6. Emits an NFS-07 evidence bundle for every decision (integrity digest + optional HMAC).

Optional add-on: a precompute service that scores known tool+payload templates offline and supplies signed verdicts, so a 5 ms budget no longer forces a choice between high false-denies and high harmful commits.

## Target buyer

- Security or platform teams inside pharma R&D or regulated finance that already have an agent pilot.
- Must have either a hard latency SLA on tool calls or an external audit requirement for agent actions.
- Decision maker: CISO / Head of AI Platform / Head of GxP IT (pharma) or Head of Trading Technology / Head of Payments Risk (finance).

## Packaging

| Component | Form | Notes |
|-----------|------|-------|
| Core gate | Python package or Go library + thin sidecar binary | Drop-in for existing agent frameworks |
| Evidence exporter | Sidecar writes JSON bundles to local disk or ships them to a customer-controlled object store | SHA-256 digest; optional HMAC with customer-held key |
| Policy | YAML / JSON policy file (deadline, hold mode, fallback, crypto inventory) | Versioned; pushed by customer |
| Precompute service | Optional container that watches the tool catalogue and pushes signed verdicts | Separate SKU |
| Control-plane dashboard | Optional; can be deferred to second customer | Shows compliance, harmful-commit rate, crypto-agility status |

## Commercial shape

- Design-partner engagement (4–8 weeks): integrate the sidecar into one agent pilot, tune policy, deliver first evidence packages.
- Paid license after the pilot: annual fee based on number of agent instances or tool-call volume.
- Precompute service priced separately once the core gate is in production.

## What is not included in v1

- Multi-region high availability.
- Real-time cryptographic operations (NFS-06 is an inventory-status check).
- Full model-based Tier-2 (rule-based stand-in until the customer supplies their own scorer).
- Guaranteed sub-millisecond p99 on arbitrary customer workloads (latency depends on host and on whether the precompute cache is warm).

## Next steps for outreach

1. Identify 3–5 teams that already have an agent pilot and a stated latency or audit constraint.
2. Offer a two-week design-partner spike: instrument one irreversible tool call, run the sidecar under their deadline, and deliver an evidence bundle.
3. Use the spike results to write the first paid statement of work.
