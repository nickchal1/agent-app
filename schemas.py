"""Shared schema and validation utilities for the Agent Command Center."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Literal, TypedDict


Priority = Literal["low", "medium", "high"]
DeliverableStatus = Literal["draft", "ready", "blocked"]
Severity = Literal["low", "medium", "high"]


class DecisionItem(TypedDict):
    title: str
    options: list[str]
    recommendation: str
    reason: str
    priority: Priority


class DeliverableItem(TypedDict):
    title: str
    content: str
    status: DeliverableStatus
    owner: str


class EscalationItem(TypedDict):
    title: str
    issue: str
    action_needed: str
    severity: Severity


class ActivityItem(TypedDict):
    summary: str
    agent: str


class AssumptionItem(TypedDict):
    text: str
    agent: str


class CommandCenterOutput(TypedDict):
    decisions: list[DecisionItem]
    deliverables: list[DeliverableItem]
    escalations: list[EscalationItem]
    activity: list[ActivityItem]
    assumptions: list[AssumptionItem]


SCHEMA_TEMPLATE = {
    "decisions": [
        {
            "title": "",
            "options": [],
            "recommendation": "",
            "reason": "",
            "priority": "low | medium | high",
        }
    ],
    "deliverables": [
        {"title": "", "content": "", "status": "draft | ready | blocked", "owner": ""}
    ],
    "escalations": [
        {"title": "", "issue": "", "action_needed": "", "severity": "low | medium | high"}
    ],
    "activity": [{"summary": "", "agent": ""}],
    "assumptions": [{"text": "", "agent": ""}],
}

ROOT_KEYS = ("decisions", "deliverables", "escalations", "activity", "assumptions")
PRIORITIES = {"low", "medium", "high"}
DELIVERABLE_STATUSES = {"draft", "ready", "blocked"}
SEVERITIES = {"low", "medium", "high"}


@dataclass
class SchemaCoercionResult:
    payload: CommandCenterOutput
    is_valid: bool
    repaired: bool
    errors: list[str]


def empty_command_center_output() -> CommandCenterOutput:
    return {
        "decisions": [],
        "deliverables": [],
        "escalations": [],
        "activity": [],
        "assumptions": [],
    }


def build_error_payload(
    agent_name: str,
    issue: str,
    action_needed: str = "Review input and retry with corrected JSON schema output.",
    severity: Severity = "medium",
) -> CommandCenterOutput:
    payload = empty_command_center_output()
    payload["escalations"].append(
        {
            "title": f"{agent_name} output issue",
            "issue": issue,
            "action_needed": action_needed,
            "severity": severity,
        }
    )
    payload["activity"].append(
        {"summary": f"{agent_name} could not produce fully valid schema output.", "agent": agent_name}
    )
    return payload


def parse_json_object(raw_text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Parse JSON from raw model output, including fenced snippets."""
    candidate = raw_text.strip()
    if not candidate:
        return None, "Empty output."

    if candidate.startswith("```"):
        lines = candidate.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        candidate = "\n".join(lines).strip()

    obj, err = _try_json_load(candidate)
    if obj is not None:
        return obj, None

    left = candidate.find("{")
    right = candidate.rfind("}")
    if left != -1 and right != -1 and right > left:
        obj, err2 = _try_json_load(candidate[left : right + 1])
        if obj is not None:
            return obj, None
        err = err2 or err

    return None, err or "Could not parse JSON object."


def _try_json_load(text: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        loaded = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, f"JSON decode error: {exc.msg} (line {exc.lineno}, col {exc.colno})"
    if not isinstance(loaded, dict):
        return None, f"Expected a JSON object, got {type(loaded).__name__}."
    return loaded, None


def validate_command_center_output(payload: Any) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return False, [f"Output must be an object, got {type(payload).__name__}."]

    payload_keys = set(payload.keys())
    expected_keys = set(ROOT_KEYS)
    if payload_keys != expected_keys:
        missing = sorted(expected_keys - payload_keys)
        extra = sorted(payload_keys - expected_keys)
        if missing:
            errors.append(f"Missing root keys: {missing}")
        if extra:
            errors.append(f"Unexpected root keys: {extra}")

    for key in ROOT_KEYS:
        value = payload.get(key)
        if not isinstance(value, list):
            errors.append(f"'{key}' must be a list.")

    for i, item in enumerate(payload.get("decisions", [])):
        if not isinstance(item, dict):
            errors.append(f"decisions[{i}] must be an object.")
            continue
        _require_fields(errors, item, "decisions", i, ("title", "options", "recommendation", "reason", "priority"))
        if "options" in item and not isinstance(item["options"], list):
            errors.append(f"decisions[{i}].options must be a list.")
        if item.get("priority") not in PRIORITIES:
            errors.append(f"decisions[{i}].priority must be one of {sorted(PRIORITIES)}.")

    for i, item in enumerate(payload.get("deliverables", [])):
        if not isinstance(item, dict):
            errors.append(f"deliverables[{i}] must be an object.")
            continue
        _require_fields(errors, item, "deliverables", i, ("title", "content", "status", "owner"))
        if item.get("status") not in DELIVERABLE_STATUSES:
            errors.append(
                f"deliverables[{i}].status must be one of {sorted(DELIVERABLE_STATUSES)}."
            )

    for i, item in enumerate(payload.get("escalations", [])):
        if not isinstance(item, dict):
            errors.append(f"escalations[{i}] must be an object.")
            continue
        _require_fields(errors, item, "escalations", i, ("title", "issue", "action_needed", "severity"))
        if item.get("severity") not in SEVERITIES:
            errors.append(f"escalations[{i}].severity must be one of {sorted(SEVERITIES)}.")

    for i, item in enumerate(payload.get("activity", [])):
        if not isinstance(item, dict):
            errors.append(f"activity[{i}] must be an object.")
            continue
        _require_fields(errors, item, "activity", i, ("summary", "agent"))

    for i, item in enumerate(payload.get("assumptions", [])):
        if not isinstance(item, dict):
            errors.append(f"assumptions[{i}] must be an object.")
            continue
        _require_fields(errors, item, "assumptions", i, ("text", "agent"))

    return len(errors) == 0, errors


def normalize_command_center_output(
    payload: Any,
    *,
    source_agent: str = "System",
) -> CommandCenterOutput:
    if not isinstance(payload, dict):
        return empty_command_center_output()

    normalized = empty_command_center_output()

    for item in _as_list(payload.get("decisions")):
        if not isinstance(item, dict):
            continue
        normalized["decisions"].append(
            {
                "title": _to_text(item.get("title")),
                "options": [str(x) for x in _as_list(item.get("options"))],
                "recommendation": _to_text(item.get("recommendation")),
                "reason": _to_text(item.get("reason")),
                "priority": _to_enum(item.get("priority"), PRIORITIES, "medium"),
            }
        )

    for item in _as_list(payload.get("deliverables")):
        if not isinstance(item, dict):
            continue
        normalized["deliverables"].append(
            {
                "title": _to_text(item.get("title")),
                "content": _to_text(item.get("content")),
                "status": _to_enum(item.get("status"), DELIVERABLE_STATUSES, "draft"),
                "owner": _to_text(item.get("owner")),
            }
        )

    for item in _as_list(payload.get("escalations")):
        if not isinstance(item, dict):
            continue
        normalized["escalations"].append(
            {
                "title": _to_text(item.get("title")),
                "issue": _to_text(item.get("issue")),
                "action_needed": _to_text(item.get("action_needed")),
                "severity": _to_enum(item.get("severity"), SEVERITIES, "medium"),
            }
        )

    for item in _as_list(payload.get("activity")):
        if not isinstance(item, dict):
            continue
        normalized["activity"].append(
            {
                "summary": _to_text(item.get("summary")),
                "agent": _to_text(item.get("agent")) or source_agent,
            }
        )

    for item in _as_list(payload.get("assumptions")):
        if not isinstance(item, dict):
            continue
        normalized["assumptions"].append(
            {"text": _to_text(item.get("text")), "agent": _to_text(item.get("agent")) or source_agent}
        )

    return normalized


def coerce_command_center_output(raw_output: Any, *, source_agent: str) -> SchemaCoercionResult:
    if isinstance(raw_output, dict):
        parsed = raw_output
        parse_errors: list[str] = []
    elif isinstance(raw_output, str):
        parsed, parse_error = parse_json_object(raw_output)
        if parsed is None:
            return SchemaCoercionResult(
                payload=empty_command_center_output(),
                is_valid=False,
                repaired=False,
                errors=[parse_error or "Unknown JSON parsing error."],
            )
        parse_errors = []
    else:
        return SchemaCoercionResult(
            payload=empty_command_center_output(),
            is_valid=False,
            repaired=False,
            errors=[f"Unsupported output type: {type(raw_output).__name__}."],
        )

    strict_valid, errors = validate_command_center_output(parsed)
    normalized = normalize_command_center_output(parsed, source_agent=source_agent)
    normalized_valid, normalized_errors = validate_command_center_output(normalized)

    return SchemaCoercionResult(
        payload=normalized,
        is_valid=normalized_valid,
        repaired=(not strict_valid) and normalized_valid,
        errors=parse_errors + ([] if strict_valid else errors) + normalized_errors,
    )


def merge_outputs(outputs: list[CommandCenterOutput]) -> CommandCenterOutput:
    merged = empty_command_center_output()
    for output in outputs:
        merged["decisions"].extend(output.get("decisions", []))
        merged["deliverables"].extend(output.get("deliverables", []))
        merged["escalations"].extend(output.get("escalations", []))
        merged["activity"].extend(output.get("activity", []))
        merged["assumptions"].extend(output.get("assumptions", []))
    return merged


def schema_template_as_json() -> str:
    return json.dumps(SCHEMA_TEMPLATE, indent=2)


def _require_fields(
    errors: list[str],
    item: dict[str, Any],
    section: str,
    index: int,
    fields: tuple[str, ...],
) -> None:
    for field in fields:
        if field not in item:
            errors.append(f"{section}[{index}] missing '{field}'.")


def _as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return []


def _to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _to_enum(value: Any, allowed: set[str], default: str) -> str:
    if isinstance(value, str) and value in allowed:
        return value
    return default
