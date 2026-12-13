"""CLI for agent-human-approval."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import HumanApprovalGate


def build_parser():
    p = argparse.ArgumentParser(
        prog="agent-human-approval", description="Check whether a tool call needs human approval."
    )
    p.add_argument("tool")
    p.add_argument("--arguments", default="{}", help="JSON arguments object")
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        gate = HumanApprovalGate()
        arguments = json.loads(args.arguments)
        needs, reason = gate.needs_approval(args.tool, arguments)
        payload = {"tool": args.tool, "needs_approval": needs, "reason": reason}
        print(
            json.dumps(payload, indent=2)
            if args.json
            else f"needs_approval={needs} reason={reason}"
        )
        return 2 if needs else 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
