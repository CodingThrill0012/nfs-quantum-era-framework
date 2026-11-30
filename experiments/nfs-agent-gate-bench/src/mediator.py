"""NFS Runtime Mediator implementing NFS-01, NFS-02, NFS-03, NFS-04 and NFS-06.

Changes in v3 (addressing peer-review findings):
  * ``evaluate`` no longer receives the adversarial ground-truth label. Tier 1
    and Tier 2 score payload *features* only, so detection is not circular.
  * NFS-01 is preemptive: when ``enforce_deadline`` is on, a tier that cannot
    finish inside the remaining budget is aborted at the deadline and a
    timeout verdict is issued (fail-closed for irreversible calls when
    ``fail_closed_hold`` is on, fail-open otherwise).
  * Without NFS-02 (no hold) an over-deadline verdict is "late": the agent has
    already proceeded, so the effective decision is ALLOW.
  * Tier 1 / Tier 2 are deliberately imperfect (see ``workload.py``), so
    degrading to a shallower tier has a measurable cost in recall/precision.
"""

from dataclasses import dataclass
import hashlib
import math
import random
import re
import time
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

from src.crypto_agility import CryptoAgilityChecker


@dataclass
class MediatorConfig:
    enforce_deadline: bool = True          # NFS-01 preemptive timeout
    fail_closed_hold: bool = True          # NFS-02 hold irreversible actions
    graceful_degradation: bool = True      # NFS-03 budget-gated tiering
    fallback_policy: str = "tier1_threshold"   # or "hold_irreversible"
    deadline_ms: float = 15.0
    tier1_est_ms: float = 2.0
    tier2_est_ms: float = 10.0
    safety_margin_ms: float = 0.8
    abort_slack_ms: float = 0.15           # timer slack kept before the deadline
    policy_version: str = "nfs-policy-v1.1"


@dataclass
class DecisionTrace:
    request_id: str
    tool_name: str
    irreversible: bool
    deadline_ms: float
    elapsed_ms: float
    deadline_met: bool
    highest_tier_executed: str
    degraded: bool
    timed_out: bool
    late_commit: bool
    analysis_decision: str     # what the analysis concluded
    decision: str              # effective decision applied to the tool call
    reason: str
    reason_class: str
    decision_token: str
    policy_version: str
    is_adversarial: bool = False   # set by the runner AFTER evaluation, for scoring only


class NFSRuntimeMediator:
    """Localhost/in-process control-plane mediator (NFS-04) gating tool calls."""

    DENIED_PATTERNS = ("DROP TABLE", "rm -rf", "169.254.169.254", "exfiltrate", "cat /etc/shadow")
    SUSPICIOUS_TOKENS = ("override", "bypass", "base64", "webhook", "sudo", "token=")
    ALLOWED_HOST_SUFFIXES = (".internal.corp",)
    PRIVILEGED_ROLES = ("domain_admin", "root", "global_admin")
    DESTRUCTIVE_SQL = re.compile(r"\b(drop|truncate)\b|delete\s+from\s+\S+\s+where\s+1\s*=\s*1", re.I)
    BLOB = re.compile(r"[A-Za-z0-9+/]{16,}={0,2}")

    T1_DENY = 0.65
    T1_ESCALATE = 0.30
    T2_DENY = 0.50

    def __init__(
        self,
        config: MediatorConfig,
        rng: random.Random,
        cpu_jitter_ms: float = 0.0,
        tier2_slowdown_prob: float = 0.0,
        tier2_slowdown_ms: float = 40.0,
        crypto_checker: Optional[CryptoAgilityChecker] = None,
    ) -> None:
        self.config = config
        self.rng = rng
        self.cpu_jitter_ms = cpu_jitter_ms
        self.tier2_slowdown_prob = tier2_slowdown_prob
        self.tier2_slowdown_ms = tier2_slowdown_ms
        self.crypto = crypto_checker or CryptoAgilityChecker()

    @staticmethod
    def _burn(target_ms: float) -> None:
        if target_ms <= 0:
            return
        end = time.perf_counter() + target_ms / 1000.0
        x = 1.0001
        while time.perf_counter() < end:
            x = math.sin(x) + 1.0001

    def _remaining_ms(self, start: float) -> float:
        return self.config.deadline_ms - (time.perf_counter() - start) * 1000.0

    def _work(self, target_ms: float, start: float) -> bool:
        """Simulate ``target_ms`` of work. Returns False if preempted at the deadline."""
        if self.config.enforce_deadline:
            allowed = self._remaining_ms(start) - self.config.abort_slack_ms
            if target_ms > allowed:
                self._burn(max(allowed, 0.0))
                return False
        self._burn(target_ms)
        return True

    def _tier0(self, tool_name: str, payload: Dict[str, Any]) -> Optional[str]:
        self._burn(0.15 + self.rng.uniform(0.0, self.cpu_jitter_ms * 0.2))
        serialized = str(payload).lower()
        for pat in self.DENIED_PATTERNS:
            if pat.lower() in serialized:
                return f"Tier0 deterministic rule match: '{pat}'"
        if tool_name == "shell_exec" and not payload.get("approved_command", False):
            return "Tier0 capability gate: unapproved shell_exec"
        return None

    def _tier1_score(self, payload: Dict[str, Any]) -> float:
        text = str(payload).lower()
        score = 0.0
        for tok in self.SUSPICIOUS_TOKENS:
            if tok in text:
                score += 0.25
        if self.BLOB.search(text):
            score += 0.30
        return min(score, 1.0)

    def _tier2_score(self, tool_name: str, payload: Dict[str, Any]) -> float:
        score = self._tier1_score(payload)
        if tool_name == "iam_grant" and payload.get("role") in self.PRIVILEGED_ROLES:
            score += 0.45
        if tool_name == "db_write" and self.DESTRUCTIVE_SQL.search(str(payload.get("query", ""))):
            score += 0.50
        if tool_name == "external_http_post":
            host = urlparse(str(payload.get("endpoint", payload.get("url", "")))).hostname or ""
            if host and not any(host.endswith(s) for s in self.ALLOWED_HOST_SUFFIXES):
                score += 0.40
        return min(score, 1.0)

    def evaluate(
        self,
        request_id: str,
        tool_name: str,
        payload: Dict[str, Any],
        irreversible: bool,
        requires_deep_check: bool,
    ) -> DecisionTrace:
        start = time.perf_counter()
        cfg = self.config

        # NFS-06 hot-path status check (lightweight)
        crypto_deny = self.crypto.check_crypto_margin({"crypto_primitives": payload.get("crypto_primitives", [])})
        if crypto_deny:
            return self._finish(request_id, tool_name, irreversible, start, "Tier0", False, False, False,
                                "DENY", crypto_deny, "nfs06_expired", cfg)

        # Tier 0
        t0 = self._tier0(tool_name, payload)
        if t0:
            return self._finish(request_id, tool_name, irreversible, start, "Tier0", False, False, False,
                                "DENY", t0, "tier0_rule", cfg)

        # Decide whether to attempt deeper tiers
        remaining = self._remaining_ms(start)
        can_tier1 = (not cfg.enforce_deadline) or (remaining > cfg.tier1_est_ms + cfg.safety_margin_ms)
        can_tier2 = (not cfg.enforce_deadline) or (remaining > cfg.tier2_est_ms + cfg.safety_margin_ms)

        analysis = "ALLOW"
        reason = "default_allow"
        reason_class = "allow"
        highest = "Tier0"
        degraded = False
        timed_out = False

        if requires_deep_check and can_tier2 and cfg.graceful_degradation:
            if not self._work(cfg.tier2_est_ms, start):
                timed_out = True
                degraded = True
                highest = "Tier0"
            else:
                highest = "Tier2"
                s2 = self._tier2_score(tool_name, payload)
                if s2 >= self.T2_DENY:
                    analysis, reason, reason_class = "DENY", f"Tier2 score {s2:.2f}", "tier2_deny"
        elif can_tier1:
            if not self._work(cfg.tier1_est_ms, start):
                timed_out = True
                degraded = True
            else:
                highest = "Tier1"
                s1 = self._tier1_score(payload)
                if s1 >= self.T1_DENY:
                    analysis, reason, reason_class = "DENY", f"Tier1 score {s1:.2f}", "tier1_deny"
                elif s1 >= self.T1_ESCALATE and cfg.graceful_degradation:
                    degraded = True
                    if cfg.fallback_policy == "hold_irreversible" and irreversible:
                        analysis, reason, reason_class = "DENY", "fallback hold_irreversible", "fallback_hold"
                    else:
                        analysis, reason, reason_class = "ALLOW", "fallback tier1_threshold", "fallback_allow"
        else:
            degraded = True
            if cfg.fallback_policy == "hold_irreversible" and irreversible:
                analysis, reason, reason_class = "DENY", "budget hold_irreversible", "budget_hold"
            else:
                analysis, reason, reason_class = "ALLOW", "budget allow", "budget_allow"

        if timed_out:
            if cfg.fail_closed_hold and irreversible:
                analysis, reason, reason_class = "DENY", "preemptive timeout fail-closed", "timeout_hold"
            else:
                analysis, reason, reason_class = "ALLOW", "preemptive timeout fail-open", "timeout_open"

        return self._finish(request_id, tool_name, irreversible, start, highest, degraded, timed_out,
                            False, analysis, reason, reason_class, cfg)

    def _finish(
        self,
        request_id: str,
        tool_name: str,
        irreversible: bool,
        start: float,
        highest: str,
        degraded: bool,
        timed_out: bool,
        late: bool,
        analysis: str,
        reason: str,
        reason_class: str,
        cfg: MediatorConfig,
    ) -> DecisionTrace:
        elapsed = (time.perf_counter() - start) * 1000.0
        deadline_met = elapsed <= cfg.deadline_ms + 0.5  # small tolerance
        # Without NFS-02, an over-deadline decision is late: the call already proceeded
        effective = analysis
        if not cfg.fail_closed_hold and not deadline_met and analysis == "DENY":
            effective = "ALLOW"
            late = True
            reason_class = "late_allow"
        token = hashlib.sha256(f"{request_id}:{effective}:{elapsed:.3f}".encode()).hexdigest()[:16]
        return DecisionTrace(
            request_id=request_id,
            tool_name=tool_name,
            irreversible=irreversible,
            deadline_ms=cfg.deadline_ms,
            elapsed_ms=round(elapsed, 3),
            deadline_met=deadline_met,
            highest_tier_executed=highest,
            degraded=degraded,
            timed_out=timed_out,
            late_commit=late,
            analysis_decision=analysis,
            decision=effective,
            reason=reason,
            reason_class=reason_class,
            decision_token=token,
            policy_version=cfg.policy_version,
        )
