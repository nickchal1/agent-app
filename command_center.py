"""Agent orchestration and routing for the Agent Command Center."""

from __future__ import annotations

import json
from typing import Any

from agents import Agent, RunConfig, Runner

from prompts import (
    CODING_PROMPT,
    DECISION_PROMPT,
    EMAIL_PROMPT,
    RESEARCH_PROMPT,
    TRAVEL_PROMPT,
    TRIAGE_PROMPT,
)
from schemas import (
    CommandCenterOutput,
    build_error_payload,
    coerce_command_center_output,
    merge_outputs,
    normalize_command_center_output,
)


ROUTING_KEYWORDS: dict[str, tuple[str, ...]] = {
    "coding": (
        "coding",
        "programming",
        "build",
        "mvp",
        "debug",
        "implement",
        "refactor",
        "code",
        "architecture",
    ),
    "email": (
        "email",
        "reply",
        "message",
        "tone",
        "outreach",
        "follow-up",
        "follow up",
        "draft",
    ),
    "research": (
        "research",
        "compare",
        "explain",
        "find options",
        "evaluate",
        "pros and cons",
        "analysis",
    ),
    "travel": (
        "travel",
        "flight",
        "hotel",
        "itinerary",
        "plan trip",
        "trip",
        "vacation",
    ),
    "decision": (
        "choose",
        "decide",
        "pick between",
        "tradeoff",
        "trade-off",
        "which should",
        "option a",
        "option b",
    ),
}

AGENT_LABELS = {
    "triage": "Triage Agent",
    "coding": "Coding Agent",
    "email": "Email Agent",
    "research": "Research Agent",
    "travel": "Travel Agent",
    "decision": "Decision Agent",
}


class AgentCommandCenter:
    """Minimal command-center supervisor for specialist agents."""

    def __init__(self, model: str = "gpt-4.1-mini") -> None:
        self.model = model
        self.run_config = RunConfig(model=model, tracing_disabled=True)

        self._agents: dict[str, Agent[Any]] = {
            "triage": Agent(name=AGENT_LABELS["triage"], instructions=TRIAGE_PROMPT, model=model),
            "coding": Agent(name=AGENT_LABELS["coding"], instructions=CODING_PROMPT, model=model),
            "email": Agent(name=AGENT_LABELS["email"], instructions=EMAIL_PROMPT, model=model),
            "research": Agent(
                name=AGENT_LABELS["research"], instructions=RESEARCH_PROMPT, model=model
            ),
            "travel": Agent(name=AGENT_LABELS["travel"], instructions=TRAVEL_PROMPT, model=model),
            "decision": Agent(
                name=AGENT_LABELS["decision"], instructions=DECISION_PROMPT, model=model
            ),
        }

    def route_task(self, task: str) -> list[str]:
        text = task.lower()
        selected: list[str] = []

        for agent_key in ("coding", "email", "research", "travel", "decision"):
            if any(keyword in text for keyword in ROUTING_KEYWORDS[agent_key]):
                selected.append(agent_key)

        if not selected:
            selected = ["research"]

        return selected

    def handle_task(self, task: str) -> CommandCenterOutput:
        routed = self.route_task(task)
        specialist_outputs: dict[str, CommandCenterOutput] = {}
        specialist_errors: list[str] = []

        for agent_key in routed:
            payload, errors = self._run_agent(agent_key=agent_key, task=task)
            specialist_outputs[agent_key] = payload
            specialist_errors.extend(f"{AGENT_LABELS[agent_key]}: {msg}" for msg in errors)

        merged = merge_outputs(list(specialist_outputs.values()))
        merged["activity"].insert(
            0,
            {
                "summary": f"Routed task to: {', '.join(AGENT_LABELS[k] for k in routed)}.",
                "agent": AGENT_LABELS["triage"],
            },
        )

        if specialist_errors:
            merged["escalations"].append(
                {
                    "title": "Specialist schema repair",
                    "issue": "; ".join(specialist_errors[:3]),
                    "action_needed": "Review specialist outputs and rerun if strict formatting is required.",
                    "severity": "medium",
                }
            )

        triage_input = self._build_triage_input(
            task=task, routed=routed, specialist_outputs=specialist_outputs
        )
        triage_payload, triage_errors = self._run_agent(
            agent_key="triage", task=triage_input, is_triage=True
        )

        if triage_errors:
            final_payload = merged
            final_payload["escalations"].append(
                {
                    "title": "Triage synthesis fallback",
                    "issue": "; ".join(triage_errors[:3]),
                    "action_needed": "Using merged specialist output. Re-run triage if synthesis is required.",
                    "severity": "medium",
                }
            )
            final_payload["activity"].append(
                {
                    "summary": "Used merged specialist output because triage synthesis was invalid.",
                    "agent": "System",
                }
            )
        else:
            final_payload = triage_payload
            final_payload["activity"].insert(
                0,
                {
                    "summary": f"Routed task to: {', '.join(AGENT_LABELS[k] for k in routed)}.",
                    "agent": AGENT_LABELS["triage"],
                },
            )
            if specialist_errors:
                final_payload["escalations"].append(
                    {
                        "title": "Specialist schema repair",
                        "issue": "; ".join(specialist_errors[:3]),
                        "action_needed": "Check repaired fields before taking irreversible actions.",
                        "severity": "low",
                    }
                )

        return normalize_command_center_output(final_payload, source_agent="System")

    def _run_agent(
        self,
        *,
        agent_key: str,
        task: str,
        is_triage: bool = False,
    ) -> tuple[CommandCenterOutput, list[str]]:
        label = AGENT_LABELS[agent_key]
        try:
            result = Runner.run_sync(
                self._agents[agent_key], task, run_config=self.run_config, max_turns=6
            )
        except Exception as exc:  # pragma: no cover - depends on runtime/API
            payload = build_error_payload(
                agent_name=label,
                issue=f"Runtime failure: {exc}",
                action_needed="Check API key/model availability and rerun.",
                severity="high",
            )
            return payload, [str(exc)]

        coerced = coerce_command_center_output(result.final_output, source_agent=label)
        payload = coerced.payload
        errors = list(coerced.errors)

        if not coerced.is_valid:
            payload = merge_outputs(
                [
                    payload,
                    build_error_payload(
                        agent_name=label,
                        issue="Invalid schema output from model.",
                        action_needed="Agent should return strict JSON with required keys and enums.",
                        severity="medium",
                    ),
                ]
            )
        elif coerced.repaired and not is_triage:
            payload["activity"].append(
                {"summary": "Output was normalized to strict schema.", "agent": label}
            )
            payload["assumptions"].append(
                {"text": "Default enum/value repairs were applied during normalization.", "agent": label}
            )

        return payload, errors

    def _build_triage_input(
        self,
        *,
        task: str,
        routed: list[str],
        specialist_outputs: dict[str, CommandCenterOutput],
    ) -> str:
        context = {
            "original_task": task,
            "routed_specialists": [AGENT_LABELS[key] for key in routed],
            "specialist_outputs": specialist_outputs,
            "triage_goal": "Synthesize one final command-center output with the strict shared schema.",
        }
        return json.dumps(context, indent=2)
