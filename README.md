# Agent Command Center (MVP)

Minimal multi-agent command-center pipeline using the OpenAI Agents SDK.

## What It Does

It routes a task to specialist agents and returns one strict command-center output schema:

- `decisions`
- `deliverables`
- `escalations`
- `activity`
- `assumptions`

This is designed for supervision, not free-form chatbot output.

## Files

- `main.py`: CLI entrypoint (`python main.py` or `python main.py "task"`)
- `command_center.py`: routing + agent execution + triage synthesis
- `prompts.py`: modular system prompts for each agent
- `schemas.py`: strict shared schema, parser, normalizer, validator
- `renderer.py`: compact terminal renderer
- `tests/`: lightweight schema/routing/renderer checks

## Setup

1. Install dependencies (if needed):
   - `pip install openai-agents`
2. Set API key:
   - `export OPENAI_API_KEY=...`
3. Optional model override:
   - `export COMMAND_CENTER_MODEL=gpt-4.1-mini`

## Run

Interactive:

```bash
python main.py
```

One-shot:

```bash
python main.py "Draft a polite follow-up email to a professor after no response for 10 days"
```

## Validation / Tests

Run lightweight local tests:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

## Example Prompts

1. `Build me a one-week MVP plan for an AI research assistant`
2. `Draft a polite follow-up email to a professor after no response for 10 days`
3. `Compare LangGraph vs OpenAI Agents SDK for a fast prototype`
4. `Plan a 5-day Tokyo trip with a focus on food and minimal hotel switching`
5. `Help me choose between two implementation approaches for an agent dashboard`
6. `Build a prototype API and draft stakeholder update email by Friday`
