def provider_policy(approved: list[str]) -> dict:
    slugs = list(dict.fromkeys(provider.strip() for provider in approved if provider.strip()))
    if not slugs:
        raise ValueError("Approve at least one OpenRouter provider before enabling AI.")
    return {"only": slugs, "allow_fallbacks": False, "require_parameters": True,
            "data_collection": "deny", "zdr": True}
