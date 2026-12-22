"""Shared HTTP client with retries, timeouts, and SQLite response caching."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional, Tuple

import httpx

from backend.config import Settings
from backend.database.repository import OceanRepository, utc_now_iso


class CachedHttpClient:
    """Fetches external scientific JSON resources with retry and local SQLite caching."""

    def __init__(
        self,
        settings: Settings,
        repository: OceanRepository,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.settings = settings
        self.repo = repository
        self.transport = transport

    def get_json(
        self,
        *,
        cache_key: str,
        source: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        ttl_seconds: Optional[int] = None,
        allow_204_empty: bool = False,
        retries: int = 2,
    ) -> Tuple[Any, bool, str]:
        """Return (payload, from_cache, retrieved_at_iso)."""
        cached = self.repo.get_cached_api(cache_key)
        if cached is not None:
            return cached["payload"], True, cached["retrieved_at"]

        req_headers = {"User-Agent": self.settings.http_user_agent, "Accept": "application/json"}
        if headers:
            req_headers.update(headers)

        last_exc: Optional[Exception] = None
        for attempt in range(retries + 1):
            try:
                client_kwargs: Dict[str, Any] = {
                    "timeout": self.settings.http_timeout_seconds,
                    "follow_redirects": True,
                }
                if self.transport is not None:
                    client_kwargs["transport"] = self.transport

                with httpx.Client(**client_kwargs) as client:
                    resp = client.get(url, params=params, headers=req_headers)

                if allow_204_empty and resp.status_code == 204:
                    retrieved_at = self.repo.set_cached_api(
                        cache_key=cache_key,
                        source=source,
                        source_url=str(resp.url),
                        payload=[],
                        ttl_seconds=ttl_seconds or self.settings.api_cache_ttl_seconds,
                    )
                    return [], False, retrieved_at

                if resp.status_code == 404:
                    return None, False, utc_now_iso()

                if resp.status_code >= 500 and attempt < retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue

                resp.raise_for_status()
                payload = resp.json() if resp.text.strip() else None
                retrieved_at = self.repo.set_cached_api(
                    cache_key=cache_key,
                    source=source,
                    source_url=str(resp.url),
                    payload=payload,
                    ttl_seconds=ttl_seconds or self.settings.api_cache_ttl_seconds,
                )
                return payload, False, retrieved_at
            except (httpx.TimeoutException, httpx.TransportError, httpx.HTTPStatusError) as exc:
                last_exc = exc
                if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code < 500:
                    raise
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise

        assert last_exc is not None
        raise last_exc
