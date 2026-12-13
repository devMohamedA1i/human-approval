"""Policy-driven human approval gate for risky tool calls."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ApprovalPolicy:
    require_for_tools: tuple[str, ...] = ("shell_exec", "delete_file", "send_email", "db_write")
    require_for_arg_patterns: tuple[str, ...] = (r"production", r"\brm\b", r"drop\s+table")
    max_amount_field: str = "amount"
    max_amount_without_approval: float = 100.0


@dataclass(frozen=True, slots=True)
class ApprovalRequest:
    tool: str
    arguments: dict
    reason: str = ""
    request_id: str = ""
    created_at: float = field(default_factory=time.time)

    def to_dict(self):
        return {
            "id": self.request_id,
            "tool": self.tool,
            "arguments": self.arguments,
            "reason": self.reason,
            "created_at": self.created_at,
        }


@dataclass(frozen=True, slots=True)
class ApprovalDecision:
    approved: bool
    reason: str = ""
    approver: str = "policy"


class HumanApprovalGate:
    def __init__(self, policy=None):
        self.policy = policy or ApprovalPolicy()
        self._pending: dict[str, ApprovalRequest] = {}
        self._counter = 0

    def needs_approval(self, tool, arguments=None):
        args = arguments or {}
        if tool in self.policy.require_for_tools:
            return True, f"tool requires approval: {tool}"
        amount = args.get(self.policy.max_amount_field)
        if isinstance(amount, (int, float)) and amount > self.policy.max_amount_without_approval:
            return True, f"amount {amount} exceeds {self.policy.max_amount_without_approval}"
        blob = json.dumps(args, default=str).lower()
        for pattern in self.policy.require_for_arg_patterns:
            if re.search(pattern, blob):
                return True, f"argument matches risky pattern: {pattern}"
        return False, ""

    def request(self, tool, arguments=None, reason=""):
        needs, why = self.needs_approval(tool, arguments)
        if not needs:
            return None
        self._counter += 1
        request_id = f"approval-{self._counter}"
        req = ApprovalRequest(tool, dict(arguments or {}), reason or why, request_id, time.time())
        self._pending[request_id] = req
        return req

    def pending(self):
        return list(self._pending.values())

    def approve(self, request_id, approver="human"):
        if request_id not in self._pending:
            raise KeyError(request_id)
        del self._pending[request_id]
        return ApprovalDecision(True, "approved", approver)

    def reject(self, request_id, approver="human", reason="rejected"):
        if request_id not in self._pending:
            raise KeyError(request_id)
        del self._pending[request_id]
        return ApprovalDecision(False, reason, approver)

    def execute(self, tool, arguments, handler, approver=None):
        req = self.request(tool, arguments)
        if req is None:
            return {"executed": True, "result": handler(**(arguments or {})), "approval": None}
        decision = approver(req) if approver else ApprovalDecision(False, "no approver configured")
        if not decision.approved:
            self._pending.pop(req.request_id, None)
            return {"executed": False, "approval": req.to_dict(), "reason": decision.reason}
        self._pending.pop(req.request_id, None)
        return {"executed": True, "result": handler(**(arguments or {})), "approval": req.to_dict()}

    def save_pending(self, path):
        data = [r.to_dict() for r in self._pending.values()]
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
        return data
