"""Terminal renderer for command-center schema output."""

from __future__ import annotations

from schemas import CommandCenterOutput


def render_command_center(output: CommandCenterOutput) -> str:
    parts = [
        _render_decisions(output["decisions"]),
        _render_deliverables(output["deliverables"]),
        _render_escalations(output["escalations"]),
        _render_activity(output["activity"]),
        _render_assumptions(output["assumptions"]),
    ]
    return "\n\n".join(parts)


def _render_decisions(items: list[dict[str, object]]) -> str:
    lines = ["=== DECISIONS ==="]
    if not items:
        lines.append("(none)")
        return "\n".join(lines)
    for i, item in enumerate(items, start=1):
        options = item.get("options", [])
        options_text = ", ".join(str(x) for x in options) if isinstance(options, list) else ""
        lines.append(f"{i}. [{str(item.get('priority', '')).upper()}] {item.get('title', '')}")
        lines.append(f"   options: {options_text}")
        lines.append(f"   recommendation: {item.get('recommendation', '')}")
        lines.append(f"   reason: {item.get('reason', '')}")
    return "\n".join(lines)


def _render_deliverables(items: list[dict[str, object]]) -> str:
    lines = ["=== DELIVERABLES ==="]
    if not items:
        lines.append("(none)")
        return "\n".join(lines)
    for i, item in enumerate(items, start=1):
        lines.append(f"{i}. [{str(item.get('status', '')).upper()}] {item.get('title', '')}")
        lines.append(f"   owner: {item.get('owner', '')}")
        lines.append(f"   content: {item.get('content', '')}")
    return "\n".join(lines)


def _render_escalations(items: list[dict[str, object]]) -> str:
    lines = ["=== ESCALATIONS ==="]
    if not items:
        lines.append("(none)")
        return "\n".join(lines)
    for i, item in enumerate(items, start=1):
        lines.append(f"{i}. [{str(item.get('severity', '')).upper()}] {item.get('title', '')}")
        lines.append(f"   issue: {item.get('issue', '')}")
        lines.append(f"   action_needed: {item.get('action_needed', '')}")
    return "\n".join(lines)


def _render_activity(items: list[dict[str, object]]) -> str:
    lines = ["=== ACTIVITY ==="]
    if not items:
        lines.append("(none)")
        return "\n".join(lines)
    for i, item in enumerate(items, start=1):
        lines.append(f"{i}. {item.get('summary', '')} [{item.get('agent', '')}]")
    return "\n".join(lines)


def _render_assumptions(items: list[dict[str, object]]) -> str:
    lines = ["=== ASSUMPTIONS ==="]
    if not items:
        lines.append("(none)")
        return "\n".join(lines)
    for i, item in enumerate(items, start=1):
        lines.append(f"{i}. {item.get('text', '')} [{item.get('agent', '')}]")
    return "\n".join(lines)
