from unittest import TestCase

from app.ai.tools import approved_call, tool_definitions


class AssistantToolsTests(TestCase):
    def test_allowlist_and_empty_argument_schema(self):
        self.assertTrue(approved_call("get_cash_summary", "{}"))
        self.assertFalse(approved_call("get_cash_summary", '{"org_id":"another-workspace"}'))
        self.assertFalse(approved_call("write_transaction", "{}"))
        self.assertFalse(approved_call("get_cash_summary", "[]"))
        self.assertTrue(all(not tool["function"]["parameters"]["additionalProperties"]
                            for tool in tool_definitions()))
