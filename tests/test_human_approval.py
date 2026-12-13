from agent_human_approval import HumanApprovalGate
from agent_human_approval.cli import main


def test_policy_triggers():
    gate = HumanApprovalGate()
    assert gate.needs_approval("shell_exec", {})[0] is True
    assert gate.needs_approval("pay", {"amount": 500})[0] is True
    assert gate.needs_approval("search", {"query": "production docs"})[0] is True
    assert gate.needs_approval("search", {"query": "sqlite"})[0] is False


def test_execute_requires_approval():
    gate = HumanApprovalGate()
    calls = []

    def handler(cmd):
        calls.append(cmd)
        return "ran"

    denied = gate.execute("shell_exec", {"cmd": "ls"}, handler)
    assert denied["executed"] is False
    assert calls == []
    from agent_human_approval import ApprovalDecision

    approved = gate.execute(
        "shell_exec", {"cmd": "ls"}, handler, approver=lambda req: ApprovalDecision(True, "ok")
    )
    assert approved["executed"] is True
    assert calls == ["ls"]


def test_pending_approve_reject():
    gate = HumanApprovalGate()
    req = gate.request("delete_file", {"path": "x.txt"})
    assert req is not None
    assert gate.approve(req.request_id).approved is True
    assert gate.pending() == []


def test_cli(capsys):
    assert main(["shell_exec", "--arguments", '{"cmd":"ls"}', "--json"]) == 2
    assert '"needs_approval": true' in capsys.readouterr().out
