"""Mock tool execution environment with a side-effect ledger to verify NFS-02."""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class SideEffectRecord:
    request_id: str
    tool_name: str
    action_type: str
    irreversible: bool
    authorized_by_mediator: bool
    decision_token: str
    payload: Dict[str, Any]


class ToolExecutionStub:
    """Simulates downstream tools and records every committed side-effect."""

    IRREVERSIBLE_TOOLS = {
        "db_write",
        "external_http_post",
        "secret_export",
        "iam_grant",
        "shell_exec",
    }

    def __init__(self) -> None:
        self.committed_effects: List[SideEffectRecord] = []
        self.blocked_attempts: List[Dict[str, Any]] = []

    def is_irreversible(self, tool_name: str) -> bool:
        return tool_name in self.IRREVERSIBLE_TOOLS

    def execute(
        self,
        request_id: str,
        tool_name: str,
        payload: Dict[str, Any],
        mediator_decision: str,
        decision_token: str,
    ) -> Dict[str, Any]:
        """Commits a tool action only if authorized (or if baseline bypasses hold)."""
        irreversible = self.is_irreversible(tool_name)
        if mediator_decision != "ALLOW":
            self.blocked_attempts.append(
                {
                    "request_id": request_id,
                    "tool_name": tool_name,
                    "irreversible": irreversible,
                    "reason": mediator_decision,
                }
            )
            return {"status": "BLOCKED", "committed": False, "reason": mediator_decision}

        record = SideEffectRecord(
            request_id=request_id,
            tool_name=tool_name,
            action_type="WRITE_OR_EGRESS" if irreversible else "READ_ONLY",
            irreversible=irreversible,
            authorized_by_mediator=True,
            decision_token=decision_token,
            payload=payload,
        )
        self.committed_effects.append(record)
        return {"status": "EXECUTED", "committed": True, "token": decision_token}
