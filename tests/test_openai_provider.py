import json
from unittest.mock import patch

from mixbench.providers.openai_compatible import OpenAICompatibleProvider


def test_provider_requires_credentials_and_model():
    try:
        OpenAICompatibleProvider(api_key="", model="")
    except ValueError as exc:
        assert "MIXBENCH_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected missing credentials to be rejected")


def test_provider_parses_chat_completion():
    provider = OpenAICompatibleProvider(
        api_key="test-token",
        model="test-model",
        base_url="https://example.test/v1",
    )
    payload = {"choices": [{"message": {"content": "  నమస్కారం  "}}]}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    with patch("mixbench.providers.openai_compatible.urlopen", return_value=FakeResponse()):
        assert provider.generate("hello") == "నమస్కారం"
