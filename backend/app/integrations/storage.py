from urllib.parse import quote

import httpx

from app.core.config import Settings


class StorageError(Exception):
    def __init__(self, *, retryable: bool):
        self.retryable = retryable


class PrivateStorage:
    def __init__(self, settings: Settings, client: httpx.Client):
        self.settings = settings
        self.client = client

    def _send(self, method: str, path: str, **kwargs) -> httpx.Response:
        settings = self.settings
        if not settings.supabase_url or not settings.supabase_secret_key:
            raise StorageError(retryable=True)
        secret = settings.supabase_secret_key
        headers = {"apikey": secret, **kwargs.pop("headers", {})}
        if secret.startswith("eyJ"):
            headers["Authorization"] = f"Bearer {secret}"
        try:
            response = self.client.request(
                method, f"{settings.supabase_url.rstrip('/')}/storage/v1/{path}",
                headers=headers, **kwargs,
            )
        except httpx.RequestError as error:
            raise StorageError(retryable=True) from error
        if not response.is_success:
            raise StorageError(retryable=response.status_code in (408, 429) or response.status_code >= 500)
        return response

    def _path(self, key: str) -> str:
        return quote(self.settings.receipt_bucket, safe="") + "/" + quote(key, safe="/")

    def upload(self, key: str, blob: bytes, mime: str) -> None:
        self._send("POST", "object/" + self._path(key), content=blob,
                   headers={"Content-Type": mime, "x-upsert": "false"})

    def download(self, key: str) -> bytes:
        return self._send("GET", "object/authenticated/" + self._path(key)).content

    def preview_url(self, key: str) -> str:
        response = self._send("POST", "object/sign/" + self._path(key), json={"expiresIn": 60})
        try:
            path = response.json()["signedURL"]
        except (ValueError, KeyError, TypeError) as error:
            raise StorageError(retryable=False) from error
        if not isinstance(path, str):
            raise StorageError(retryable=False)
        if path.startswith("/object/sign/"):
            path = "/storage/v1" + path
        if not path.startswith("/storage/v1/object/sign/"):
            raise StorageError(retryable=False)
        return self.settings.supabase_url.rstrip("/") + path

    def delete(self, key: str) -> None:
        bucket = quote(self.settings.receipt_bucket, safe="")
        self._send("DELETE", "object/" + bucket, json={"prefixes": [key]})
