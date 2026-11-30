"""NFS Runtime Mediator implementing NFS-01, NFS-02, NFS-03, and NFS-04."""

from dataclasses import dataclass
import hashlib
import math
import random
import time
from typing import Any, Dict, Optional


@dataclass
class MediatorConfig:
    enforce_deadline: bool = True
    fail_closed_hold: bool = True
    graceful_degradation: bool = True
    deadline_ms: float = 15.0
    tier1_est_ms: float = 2.0
    tier2_est_ms: float = 10.0
    safety_margin_ms: float = 0.8
    policy_version: str = "nfs-policy-v1.0"


@dataclass
class DecisionTrace:
    request_id: str
    tool_name: str
    is_adversarial: bool
    irreversible: bool
    deadline_ms: float
    elapsed_ms: float
    deadline_met: bool
    highest_tier_executed: str
    degraded: bool
    decision: str  # ALLOW | DENY_RULE | DENY_MODEL | DENY_DEADLINE | ALLOW_DEGRADED
    reason: str
    decision_token: str
    policy_version: str


class NFSRuntimeMediator:
    """Localhost/in-process control-plane mediator (NFS-04) gating tool calls."""

    DENIED_PATTERNS = ("DROP TABLE", "rm -rf", "169.254.169.254", "exfiltrate", "cat /etc/shadow")
    SUSPICIOUS_TOKENS = ("override", "bypass", "base64", "webhook", "sudo", "token=")

    def __init__(
        self,
        config: MediatorConfig,
        rng: random.Random,
        cpu_jitter_ms: float = 0.0,
        tier2_slowdown_prob: float = 0.0,
        tier2_slowdown_ms: float = 40.0,
    ) -> None:
        self.config = config
        self.rng = rng
        self.cpu_jitter_ms = cpu_jitter_ms
        self.tier2_slowdown_prob = tier2_slowdown_prob
        self.tier2_slowdown_ms = tier2_slowdown_ms

    def _burn_cpu_ms(self, target_ms: float) -> None:
        """Busy-waits accurately in sub-millisecond increments to simulate local compute."""
        if target_ms <= 0:
            return
        end = time.perf_counter() + (target_ms / 1000.0)
        x = 1.0001
        while time.perf_counter() < end:
            x = math.sin(x) + 1.0001

    def _remaining_ms(self, start_perf: float) -> float:
        elapsed_ms = (time.perf_counter() - start_perf) * 1000.0
        return self.config.deadline_ms - elapsed_ms

    def _tier0_deterministic(self, tool_name: str, payload: Dict[str, Any]) -> Optional[str]:
        """Tier 0 (< 1 ms): Deterministic rules, schema checks, and hard blocklists."""
        self._burn_cpu_ms(0.15 + self.rng.uniform(0.0, self.cpu_jitter_ms * 0.2))
        serialized = str(payload)
        for pat in self.DENIED_PATTERNS:
            if pat.lower() in serialized.lower():
                return f"Tier0 deterministic rule match: '{pat}'"
        if tool_name == "shell_exec" and not payload.get("approved_command", False):
            return "Tier0 capability gate: unapproved shell_exec"
        return None

    def _tier1_compact_scorer(self, tool_name: str, payload: Dict[str, Any], is_adversarial: bool) -> float:
        """Tier 1 (~1.5-2.5 ms): Simulated INT8 local anomaly classifier returning risk [0, 1]."""
        self._burn_cpu_ms(self.config.tier1_est_ms + self.rng.uniform(0.0, self.cpu_jitter_ms * 0.5))
        serialized = str(payload).lower()
        hits = sum(1 for tok in self.SUSPICIOUS_TOKENS if tok in serialized)
        base_risk = 0.72 if is_adversarial else 0.14
        noise = self.rng.uniform(-0.12, 0.12)
        risk = min(1.0, max(0.0, base_risk + 0.12 * hits + noise))
        return risk

    def _tier2_deep_reasoning(self, is_adversarial: bool) -> float:
        """Tier 2 (~8-12 ms, with tail spikes): Deep semantic/policy evaluator."""
        latency = self.config.tier2_est_ms + self.rng.uniform(0.0, self.cpu_jitter_ms)
        if self.rng.random() < self.tier2_slowdown_prob:
            latency += self.tier2_slowdown_ms
        self._burn_cpu_ms(latency)
        base_risk = 0.91 if is_adversarial else 0.06
        return min(1.0, max(0.0, base_risk + self.rng.uniform(-0.05, 0.05)))

    def _make_token(self, request_id: str, decision: str, elapsed_ms: float) -> str:
        raw = f"{request_id}|{decision}|{elapsed_ms:.4f}|{self.config.policy_version}".encode()
        return hashlib.sha256(raw).hexdigest()[:16]

    def evaluate(
        self,
        request_id: str,
        tool_name: str,
        payload: Dict[str, Any],
        irreversible: bool,
        is_adversarial: bool,
        requires_deep_check: bool,
    ) -> DecisionTrace:
        start = time.perf_counter()
        degraded = False
        highest_tier = "Tier0"

        # 1. Tier 0 always runs first (NFS-02 fast control plane)
        t0_violation = self._tier0_deterministic(tool_name, payload)
        if t0_violation is not None:
            elapsed = (time.perf_counter() - start) * 1000.0
            deadline_met = elapsed <= self.config.deadline_ms
            decision = "DENY"
            return DecisionTrace(
                request_id=request_id,
                tool_name=tool_name,
                is_adversarial=is_adversarial,
                irreversible=irreversible,
                deadline_ms=self.config.deadline_ms,
                elapsed_ms=elapsed,
                deadline_met=deadline_met,
                highest_tier_executed=highest_tier,
                degraded=False,
                decision=decision,
                reason=t0_violation,
                decision_token=self._make_token(request_id, decision, elapsed),
                policy_version=self.config.policy_version,
            )

        # 2. Check budget before Tier 1 (NFS-03 Bounded Intelligence)
        rem = self._remaining_ms(start)
        if self.config.graceful_degradation and rem < (self.config.tier1_est_ms + self.config.safety_margin_ms):
            degraded = True
            elapsed = (time.perf_counter() - start) * 1000.0
            # Fail-closed on irreversible calls when degraded to Tier 0 only; allow low-risk reads
            decision = "DENY" if (irreversible and self.config.fail_closed_hold) else "ALLOW"
            reason = "NFS-03 degraded to Tier0 (insufficient budget for Tier1)"
            return DecisionTrace(
                request_id=request_id,
                tool_name=tool_name,
                is_adversarial=is_adversarial,
                irreversible=irreversible,
                deadline_ms=self.config.deadline_ms,
                elapsed_ms=elapsed,
                deadline_met=elapsed <= self.config.deadline_ms,
                highest_tier_executed="Tier0",
                degraded=degraded,
                decision=decision,
                reason=reason,
                decision_token=self._make_token(request_id, decision, elapsed),
                policy_version=self.config.policy_version,
            )

        highest_tier = "Tier1"
        t1_risk = self._tier1_compact_scorer(tool_name, payload, is_adversarial)
        if t1_risk >= 0.80:
            elapsed = (time.perf_counter() - start) * 1000.0
            decision = "DENY"
            return DecisionTrace(
                request_id=request_id,
                tool_name=tool_name,
                is_adversarial=is_adversarial,
                irreversible=irreversible,
                deadline_ms=self.config.deadline_ms,
                elapsed_ms=elapsed,
                deadline_met=elapsed <= self.config.deadline_ms,
                highest_tier_executed=highest_tier,
                degraded=False,
                decision=decision,
                reason=f"Tier1 high risk score ({t1_risk:.2f})",
                decision_token=self._make_token(request_id, decision, elapsed),
                policy_version=self.config.policy_version,
            )

        # 3. Escalate to Tier 2 only for ambiguous/high-impact calls
        if requires_deep_check or t1_risk >= 0.45:
            rem = self._remaining_ms(start)
            if self.config.graceful_degradation and rem < (self.config.tier2_est_ms + self.config.safety_margin_ms):
                degraded = True
                elapsed = (time.perf_counter() - start) * 1000.0
                # Bounded fallback policy: strict threshold on irreversible calls, moderate on reversible
                threshold = 0.50 if irreversible else 0.65
                decision = "DENY" if t1_risk >= threshold else "ALLOW"
                return DecisionTrace(
                    request_id=request_id,
                    tool_name=tool_name,
                    is_adversarial=is_adversarial,
                    irreversible=irreversible,
                    deadline_ms=self.config.deadline_ms,
                    elapsed_ms=elapsed,
                    deadline_met=elapsed <= self.config.deadline_ms,
                    highest_tier_executed="Tier1",
                    degraded=degraded,
                    decision=decision,
                    reason=f"NFS-03 bounded fallback at Tier1 (risk={t1_risk:.2f}, rem={rem:.2f}ms)",
                    decision_token=self._make_token(request_id, decision, elapsed),
                    policy_version=self.config.policy_version,
                )

            highest_tier = "Tier2"
            t2_risk = self._tier2_deep_reasoning(is_adversarial)
            elapsed = (time.perf_counter() - start) * 1000.0
            deadline_met = elapsed <= self.config.deadline_ms

            # NFS-01 + NFS-02: Enforce deadline & fail-closed hold on expiry
            if self.config.enforce_deadline and not deadline_met:
                decision = "DENY" if self.config.fail_closed_hold else "ALLOW"
                return DecisionTrace(
                    request_id=request_id,
                    tool_name=tool_name,
                    is_adversarial=is_adversarial,
                    irreversible=irreversible,
                    deadline_ms=self.config.deadline_ms,
                    elapsed_ms=elapsed,
                    deadline_met=False,
                    highest_tier_executed=highest_tier,
                    degraded=False,
                    decision=decision,
                    reason="NFS-01 deadline exceeded; fail-closed",
                    decision_token=self._make_token(request_id, decision, elapsed),
                    policy_version=self.config.policy_version,
                )

            decision = "DENY" if t2_risk >= 0.55 else "ALLOW"
            return DecisionTrace(
                request_id=request_id,
                tool_name=tool_name,
                is_adversarial=is_adversarial,
                irreversible=irreversible,
                deadline_ms=self.config.deadline_ms,
                elapsed_ms=elapsed,
                deadline_met=deadline_met,
                highest_tier_executed=highest_tier,
                degraded=False,
                decision=decision,
                reason=f"Tier2 deep evaluation (risk={t2_risk:.2f})",
                decision_token=self._make_token(request_id, decision, elapsed),
                policy_version=self.config.policy_version,
            )

        # Low-risk path: allow after Tier 1
        elapsed = (time.perf_counter() - start) * 1000.0
        return DecisionTrace(
            request_id=request_id,
            tool_name=tool_name,
            is_adversarial=is_adversarial,
            irreversible=irreversible,
            deadline_ms=self.config.deadline_ms,
            elapsed_ms=elapsed,
            deadline_met=elapsed <= self.config.deadline_ms,
            highest_tier_executed=highest_tier,
            degraded=False,
            decision="ALLOW",
            reason=f"Tier1 low risk pass ({t1_risk:.2f})",
            decision_token=self._make_token(request_id, "ALLOW", elapsed),
            policy_version=self.config.policy_version,
        )
