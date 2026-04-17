"""Minimal PostHog HTTP client.

Reads credentials from environment variables (see .env.example). No SDK; uses
the standard library only so it can be dropped into any script in this repo.
"""

import json
import os
import urllib.error
import urllib.request
from typing import Any, Optional


class PostHogConfigError(RuntimeError):
    pass


class PostHogClient:
    def __init__(
        self,
        host: Optional[str] = None,
        project_id: Optional[str] = None,
        project_api_key: Optional[str] = None,
        personal_api_key: Optional[str] = None,
    ) -> None:
        self.host = (host or os.environ.get("POSTHOG_HOST", "https://us.i.posthog.com")).rstrip("/")
        self.project_id = project_id or os.environ.get("POSTHOG_PROJECT_ID")
        self.project_api_key = project_api_key or os.environ.get("POSTHOG_PROJECT_API_KEY")
        self.personal_api_key = personal_api_key or os.environ.get("POSTHOG_PERSONAL_API_KEY")

    def capture(self, event: str, distinct_id: str, properties: Optional[dict] = None) -> dict:
        if not self.project_api_key:
            raise PostHogConfigError("POSTHOG_PROJECT_API_KEY is not set")
        payload = {
            "api_key": self.project_api_key,
            "event": event,
            "distinct_id": distinct_id,
            "properties": properties or {},
        }
        return self._request("POST", "/i/v0/e/", body=payload)

    def query(self, hogql: str) -> dict:
        if not (self.personal_api_key and self.project_id):
            raise PostHogConfigError(
                "POSTHOG_PERSONAL_API_KEY and POSTHOG_PROJECT_ID are required for queries"
            )
        path = f"/api/projects/{self.project_id}/query/"
        body = {"query": {"kind": "HogQLQuery", "query": hogql}}
        return self._request("POST", path, body=body, auth=True)

    def _request(self, method: str, path: str, body: Any = None, auth: bool = False) -> dict:
        url = f"{self.host}{path}"
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": "application/json"}
        if auth:
            headers["Authorization"] = f"Bearer {self.personal_api_key}"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read().decode() or "{}"
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"PostHog {method} {path} failed: {e.code} {e.read().decode()}")


if __name__ == "__main__":
    client = PostHogClient()
    print(f"host={client.host} project_id={client.project_id or '(unset)'}")
    print(f"project_api_key={'set' if client.project_api_key else 'unset'}")
    print(f"personal_api_key={'set' if client.personal_api_key else 'unset'}")
