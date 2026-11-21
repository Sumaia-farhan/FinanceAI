from unittest import TestCase

from app.ai.structured import category_suggestion
from app.ai.tools import approved_call, tool_definitions


class AssistantToolsTests(TestCase):
    def test_allowlist_and_empty_argument_schema(self):
        self.assertTrue(approved_call("get_cash_summary", "{}"))
        self.assertFalse(approved_call("get_cash_summary", '{"org_id":"another-workspace"}'))
        self.assertFalse(approved_call("write_transaction", "{}"))
        self.assertFalse(approved_call("get_cash_summary", "[]"))
        self.assertTrue(all(not tool["function"]["parameters"]["additionalProperties"]
                            for tool in tool_definitions()))


    def test_expense_suggestion_checks_scope_and_shape(self):
        self.assertEqual(category_suggestion('{"category_id":"local","reason":"Office supplies"}', {"local"})["category_id"], "local")
        for payload in (
            '{"category_id":"another-workspace","reason":"Unknown"}',
            '{"category_id":"local","reason":"Test","apply":true}',
            'not JSON',
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                category_suggestion(payload, {"local"})
