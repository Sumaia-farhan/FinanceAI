import json


def structured_object(content, *, maximum: int = 16_000) -> dict:
    if not isinstance(content, str) or len(content) > maximum:
        raise ValueError("Invalid structured response.")
    value = json.loads(content)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def category_suggestion(content, allowed: set[str]) -> dict:
    value = structured_object(content, maximum=1500)
    if set(value) != {"category_id", "reason"}:
        raise ValueError("Unexpected category fields.")
    category = value["category_id"]
    reason = value["reason"]
    if category is not None and (not isinstance(category, str) or category not in allowed):
        raise ValueError("Category must be an authorized option.")
    if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 250:
        raise ValueError("Invalid reason.")
    return {"category_id": category, "reason": reason.strip()}
