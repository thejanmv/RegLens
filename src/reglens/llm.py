"""Thin Groq client. Swap providers by writing another class with the same method."""

from dataclasses import dataclass
from typing import Any

import httpx


class LLMUnavailable(Exception):
    """The provider refused, timed out or hit its rate limit."""


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


class GroqClient:
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.model = model
        self._http = httpx.Client(
            base_url=base_url, headers={"Authorization": f"Bearer {api_key}"}, timeout=30
        )

    def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> Completion:
        body = {
            "model": self.model,
            "temperature": 0,
            # Includes the model's hidden reasoning. At 1500, longer answers were cut off mid-JSON.
            "max_completion_tokens": 3000,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": schema},
            },
        }
        try:
            response = self._http.post("/chat/completions", json=body)
            response.raise_for_status()
            data = response.json()
            return Completion(
                text=data["choices"][0]["message"]["content"] or "",
                input_tokens=data["usage"]["prompt_tokens"],
                output_tokens=data["usage"]["completion_tokens"],
            )
        except httpx.HTTPStatusError as exc:
            raise LLMUnavailable(f"provider returned {exc.response.status_code}") from exc
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise LLMUnavailable(type(exc).__name__) from exc
