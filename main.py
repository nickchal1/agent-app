"""CLI entrypoint for the Agent Command Center."""

from __future__ import annotations

import argparse
import os
import sys

from command_center import AgentCommandCenter
from renderer import render_command_center


def main() -> int:
    parser = argparse.ArgumentParser(description="Agent Command Center CLI")
    parser.add_argument("task", nargs="*", help="Optional task text")
    args = parser.parse_args()

    task = " ".join(args.task).strip()
    if not task:
        try:
            task = input("Enter task: ").strip()
        except EOFError:
            task = ""

    if not task:
        print("No task provided.")
        return 1

    if not os.getenv("OPENAI_API_KEY"):
        print("Missing OPENAI_API_KEY environment variable.")
        return 1

    model = os.getenv("COMMAND_CENTER_MODEL", "gpt-4.1-mini")
    center = AgentCommandCenter(model=model)
    output = center.handle_task(task)
    print(render_command_center(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
