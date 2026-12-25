"""OpenAI-compatible chat completions provider using the Python standard library."""

from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class OpenAICompatibleProvider:
    """Call an OpenAI-compatible /chat/completions endpoint.

    Configuration:
      MIXBENCH_API_KEY: required bearer token
      MIXBENCH_MODEL: required model identifier
      MIXBENCH_BASE_URL: optional API base URL (defaults to OpenAI)
      MIXBENCH_TIMEOUT: optional request timeout in seconds
    """

    name = "openai-compatible"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("MIXBENCH_API_KEY")
        self.model = model or os.getenv("MIXBENCH_MODEL")
        self.base_url = (base_url or os.getenv("MIXBENCH_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.timeout = timeout or float(os.getenv("MIXBENCH_TIMEOUT", "60"))

        if not self.api_key:
            raise ValueError("MIXBENCH_API_KEY is required for the openai-compatible provider")
        if not self.model:
            raise ValueError("MIXBENCH_MODEL is required for the openai-compatible provider")
        if self.timeout <= 0:
            raise ValueError("MIXBENCH_TIMEOUT must be greater than zero")

    def generate(self, prompt: str) -> str:
        """Generate one response from the configured chat model."""
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }
        request = Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1000]
            raise RuntimeError(f"Model API returned HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError) as exc:
            raise RuntimeError(f"Could not reach model API: {exc}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Model API returned an invalid JSON response") from exc

        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Model API response did not contain choices[0].message.content") from exc

        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Model API returned an empty or non-text response")
        return content.strip()
