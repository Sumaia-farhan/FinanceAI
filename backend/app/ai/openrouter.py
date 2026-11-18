from dataclasses import dataclass
from time import monotonic, sleep

import httpx

from app.ai.routing import provider_policy
from app.core.config import Settings


class ProviderError(Exception):
    def __init__(self, code: str, *, retryable: bool = False):
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class Completion:
    message: dict
    usage: dict


class OpenRouter:
    def __init__(self, settings: Settings, client: httpx.Client):
        self.settings = settings
        self.client = client

    def configured(self) -> bool:
        return bool(self.settings.openrouter_api_key and any(
            provider.strip() for provider in self.settings.openrouter_approved_providers
        ))

    def _request(self, method: str, path: str, deadline: float, **kwargs) -> dict:
        if not self.configured():
            raise ProviderError("provider_unconfigured")
        for attempt in range(2):
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise ProviderError("provider_timeout")
            try:
                response = self.client.request(
                    method, self.settings.openrouter_base_url + path, timeout=min(remaining, 12),
                    headers={"Authorization": f"Bearer {self.settings.openrouter_api_key}"},
                    **kwargs,
                )
            except httpx.TimeoutException:
                failure = ProviderError("provider_timeout", retryable=True)
            except httpx.RequestError:
                failure = ProviderError("provider_unavailable", retryable=True)
            else:
                if response.is_success:
                    try:
                        data = response.json()
                    except ValueError as error:
                        raise ProviderError("invalid_provider_payload") from error
                    if not isinstance(data, dict) or data.get("error"):
                        raise ProviderError("invalid_provider_payload")
                    return data
                retryable = response.status_code == 429 or response.status_code >= 500
                failure = ProviderError("provider_unavailable" if retryable else "provider_rejected",
                                        retryable=retryable)
            if not failure.retryable or attempt == 1 or deadline - monotonic() <= 0.25:
                raise failure
            sleep(0.25)
        raise ProviderError("provider_unavailable")

    def require_support(
        self, model: str, deadline: float, *, parameters: tuple[str, ...] = (), vision: bool = False,
    ) -> None:
        catalog = self._request("GET", "/models", deadline)
        models = catalog.get("data")
        if not isinstance(models, list):
            raise ProviderError("invalid_provider_payload")
        for item in models:
            if not isinstance(item, dict) or item.get("id") != model:
                continue
            capabilities = item.get("supported_parameters") or []
            modalities = (item.get("architecture") or {}).get("input_modalities") or []
            if set(parameters).issubset(capabilities) and (not vision or "image" in modalities):
                return
        raise ProviderError("unsupported_model")

    def complete(self, model: str, messages: list[dict], deadline: float, **options) -> Completion:
        payload = {
            "model": model, "messages": messages, "stream": False,
            "max_tokens": self.settings.ai_max_tokens, "temperature": self.settings.ai_temperature,
            "provider": provider_policy(self.settings.openrouter_approved_providers), **options,
        }
        data = self._request("POST", "/chat/completions", deadline, json=payload)
        try:
            message = data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as error:
            raise ProviderError("invalid_provider_payload") from error
        if not isinstance(message, dict):
            raise ProviderError("invalid_provider_payload")
        usage = data.get("usage")
        return Completion(message, usage if isinstance(usage, dict) else {})
