import json

TOOL_NAMES = {
    "get_income_summary": "Get total posted income for the selected period.",
    "get_expense_summary": "Get total posted expenses and expense categories for the selected period.",
    "get_cash_summary": "Get verified net cash flow and closing cash for the selected period.",
    "get_budget_status": "Get verified limits, spending and warning thresholds for the month containing the selected end date.",
}


def tool_definitions() -> list[dict]:
    return [{"type": "function", "function": {
        "name": name, "description": purpose,
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    }} for name, purpose in TOOL_NAMES.items()]


def approved_call(name: str, arguments: str) -> bool:
    if name not in TOOL_NAMES or len(arguments) > 256:
        return False
    try:
        return json.loads(arguments) == {}
    except (ValueError, TypeError):
        return False
