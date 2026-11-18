from unittest import TestCase

from app.ai.routing import provider_policy


class RoutingTests(TestCase):
    def test_empty_allowlist_fails_closed(self):
        with self.assertRaises(ValueError):
            provider_policy([" ", ""])

    def test_policy_disallows_unapproved_fallbacks_and_retention(self):
        self.assertEqual(provider_policy(["approved", "approved"]), {
            "only": ["approved"], "allow_fallbacks": False, "require_parameters": True,
            "data_collection": "deny", "zdr": True,
        })
