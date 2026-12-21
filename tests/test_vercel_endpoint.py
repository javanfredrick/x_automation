import os
import unittest
from unittest.mock import patch

from api.cron import publishing_is_enabled


class VercelPublishingGateTests(unittest.TestCase):
    def test_gate_is_closed_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(publishing_is_enabled())

    def test_all_switches_are_required(self):
        with patch.dict(
            os.environ,
            {
                "BOT_ENABLED": "true",
                "POST_TO_X": "true",
                "X_AUTOMATION_PUBLISH_APPROVAL": "APPROVED",
            },
            clear=True,
        ):
            self.assertTrue(publishing_is_enabled())

    def test_wrong_approval_keeps_gate_closed(self):
        with patch.dict(
            os.environ,
            {
                "BOT_ENABLED": "true",
                "POST_TO_X": "true",
                "X_AUTOMATION_PUBLISH_APPROVAL": "NOT_APPROVED",
            },
            clear=True,
        ):
            self.assertFalse(publishing_is_enabled())


if __name__ == "__main__":
    unittest.main()
