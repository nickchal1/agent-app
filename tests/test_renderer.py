from __future__ import annotations

import unittest

from renderer import render_command_center
from schemas import empty_command_center_output


class RendererTests(unittest.TestCase):
    def test_renderer_has_required_sections(self) -> None:
        text = render_command_center(empty_command_center_output())
        self.assertIn("=== DECISIONS ===", text)
        self.assertIn("=== DELIVERABLES ===", text)
        self.assertIn("=== ESCALATIONS ===", text)
        self.assertIn("=== ACTIVITY ===", text)
        self.assertIn("=== ASSUMPTIONS ===", text)


if __name__ == "__main__":
    unittest.main()
