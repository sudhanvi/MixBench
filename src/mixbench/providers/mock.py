"""Deterministic local provider for offline development."""


class MockProvider:
    """A predictable echo provider, not an AI model or a quality baseline."""

    name = "mock"

    def generate(self, prompt: str) -> str:
        return f"Demonstration response: {prompt}"
