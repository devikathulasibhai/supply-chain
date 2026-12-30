"""The one way the API talks to Weaviate Cloud (DR-07 spec §4, §6.3, §9; plan §18 #16).

A small client for Weaviate's REST and GraphQL API over httpx (spec §13 OQ-21 (a)). It knows
nothing about reviews or orders: `app/modules/investigations/complaints.py` decides what is
sent. Like `llm.py` for OpenAI, it keeps every network call out of the feature modules.

- The URL must be https:// (config.weaviate_url) and the key goes only to that URL, as
  `Authorization: Bearer`; redirects are never followed, so the key cannot be sent elsewhere.
- Every failure is raised as `WeaviateUnavailable(kind)`; the kind is safe to log (no URL,
  key or response text).
"""

from __future__ import annotations

import json
from typing import Any

import httpx

from app.core import config

DEFAULT_TIMEOUT_SECONDS = 5.0


class WeaviateUnavailable(Exception):
    """Weaviate could not be used; `kind` names why, for the log."""

    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


class WeaviateClient:
    def __init__(self, url: str, api_key: str, *, http: httpx.Client | None = None):
        if not url.lower().startswith("https://"):
            raise WeaviateUnavailable("not_configured")
        self._url = url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._http = http or httpx.Client(follow_redirects=False)
        self._owns_http = http is None

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> WeaviateClient:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        body: Any = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        allow: tuple[int, ...] = (),
    ) -> Any:
        """Send one request to `path` under the cluster URL and return its JSON (None if empty).

        A status in `allow` is returned as None instead of raised (e.g. 404 on a delete).
        """
        if not path.startswith("/v1/"):
            raise ValueError("Weaviate paths start with /v1/")
        try:
            response = self._http.request(
                method,
                self._url + path,
                headers=self._headers,
                json=body,
                timeout=httpx.Timeout(timeout),
                follow_redirects=False,
            )
        except httpx.TimeoutException as exc:
            raise WeaviateUnavailable("timeout") from exc
        except httpx.HTTPError as exc:
            raise WeaviateUnavailable("unreachable") from exc
        status = response.status_code
        if status in allow:
            return None
        if status in (401, 403):
            raise WeaviateUnavailable("unauthorized")
        if status == 429:
            raise WeaviateUnavailable("rate_limited")
        if status >= 300:
            raise WeaviateUnavailable(f"http_{status}")
        if not response.content:
            return None
        try:
            return response.json()
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise WeaviateUnavailable("bad_response") from exc

    def graphql(self, query: str, *, timeout: float = DEFAULT_TIMEOUT_SECONDS) -> dict:
        """Run one GraphQL query and return its `data`; GraphQL `errors` are a failure."""
        answer = self.request("POST", "/v1/graphql", body={"query": query}, timeout=timeout)
        if not isinstance(answer, dict):
            raise WeaviateUnavailable("bad_response")
        if answer.get("errors"):
            raise WeaviateUnavailable("graphql_error")
        data = answer.get("data")
        if not isinstance(data, dict):
            raise WeaviateUnavailable("bad_response")
        return data


def get_weaviate_client(*, http: httpx.Client | None = None) -> WeaviateClient:
    """A client for the configured cluster; `WeaviateUnavailable("not_configured")` without one."""
    url, key = config.weaviate_url(), config.weaviate_api_key()
    if url is None or key is None:
        raise WeaviateUnavailable("not_configured")
    return WeaviateClient(url, key, http=http)
