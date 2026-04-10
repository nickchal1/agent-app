from __future__ import annotations

import unittest

from schemas import (
    coerce_command_center_output,
    empty_command_center_output,
    normalize_command_center_output,
    validate_command_center_output,
)


class SchemaTests(unittest.TestCase):
    def test_empty_payload_valid(self) -> None:
        payload = empty_command_center_output()
        valid, errors = validate_command_center_output(payload)
        self.assertTrue(valid)
        self.assertEqual(errors, [])

    def test_normalize_repairs_enums(self) -> None:
        raw = {
            "decisions": [
                {
                    "title": "Pick stack",
                    "options": ["A", "B"],
                    "recommendation": "A",
                    "reason": "faster",
                    "priority": "urgent",
                }
            ],
            "deliverables": [],
            "escalations": [],
            "activity": [],
            "assumptions": [],
        }
        normalized = normalize_command_center_output(raw, source_agent="Test Agent")
        self.assertEqual(normalized["decisions"][0]["priority"], "medium")

    def test_coerce_from_fenced_json(self) -> None:
        text = """```json
{
  "decisions": [],
  "deliverables": [],
  "escalations": [],
  "activity": [{"summary": "done", "agent": "Research Agent"}],
  "assumptions": []
}
```"""
        coerced = coerce_command_center_output(text, source_agent="Research Agent")
        self.assertTrue(coerced.is_valid)
        self.assertEqual(coerced.payload["activity"][0]["summary"], "done")


if __name__ == "__main__":
    unittest.main()
