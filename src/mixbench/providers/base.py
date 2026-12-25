"""Provider interface."""

from typing import Protocol


class ModelProvider(Protocol):
    """Minimal provider adapter contract."""

    name: str

    def generate(self, prompt: str) -> str:
        """Return a model response for a prompt."""
        ...
