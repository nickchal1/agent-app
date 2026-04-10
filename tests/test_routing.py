from __future__ import annotations

import unittest

from command_center import AgentCommandCenter


class RoutingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.center = AgentCommandCenter(model="gpt-4.1-mini")

    def test_coding_route(self) -> None:
        routed = self.center.route_task("Help me debug and build an MVP API.")
        self.assertIn("coding", routed)

    def test_email_route(self) -> None:
        routed = self.center.route_task("Rewrite this email tone and draft a reply.")
        self.assertIn("email", routed)

    def test_research_route(self) -> None:
        routed = self.center.route_task("Compare two frameworks and explain tradeoffs.")
        self.assertIn("research", routed)

    def test_travel_route(self) -> None:
        routed = self.center.route_task("Plan a trip itinerary with flights and hotel options.")
        self.assertIn("travel", routed)

    def test_decision_route(self) -> None:
        routed = self.center.route_task("Help me choose between option A and option B.")
        self.assertIn("decision", routed)


if __name__ == "__main__":
    unittest.main()
