# agent-human-approval

Policy-driven human-in-the-loop gate for destructive or high-risk tool calls.
Built with Python for agentic AI systems and MCP servers, it is designed to run locally and be exercised entirely offline in tests.

## Problem

Autonomous agents should pause before shell commands, deletions, payments, and production changes. This gate makes that policy explicit and testable.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Check a call:

```bash
agent-human-approval shell_exec --arguments '{"cmd":"ls"}' --json
```

3. Execute only after approval:

```python
gate.execute("send_email", args, handler, approver=lambda req: ApprovalDecision(True))
```

## Architecture

Policies trigger on tool name, risky argument patterns, or amounts above a threshold. `execute` creates a pending request, asks the approver callback, and runs the handler only on approval. Pending requests can be persisted as JSON.

## Usage

CLI flags: positional `tool`, `--arguments JSON`, and `--json`. Exit code `2` means approval is required.

## License

Apache-2.0. See [LICENSE](LICENSE).
