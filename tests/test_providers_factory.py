"""Tests for chirppy.providers.factory module."""

from unittest.mock import patch

import pytest

from chirppy.models import Message
from chirppy.providers.factory import make_provider
from chirppy.providers.registry import PROVIDERS


@pytest.fixture
def cleanup_provider():
    """Cleanup fixture to remove test providers after test."""
    providers_to_clean = []
    yield providers_to_clean
    for name in providers_to_clean:
        if name in PROVIDERS:
            del PROVIDERS[name]


def test_make_provider_creates_and_returns_send_functions(cleanup_provider):
    """make_provider returns tuple of (send, async_send)."""

    def resolve_url(url=None):
        return url or "https://default.example.com"

    def build_payload(message, **kwargs):
        return {"text": message.text}

    with patch("chirppy.providers.factory.post"):
        send, async_send = make_provider(
            "test_provider_create",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        assert callable(send)
        assert callable(async_send)
        cleanup_provider.append("test_provider_create")


def test_make_provider_registers_provider(cleanup_provider):
    """make_provider registers provider in PROVIDERS registry."""

    def resolve_url(url=None):
        return "https://example.com"

    def build_payload(message, **kwargs):
        return {}

    with patch("chirppy.providers.factory.post"):
        make_provider(
            "test_registry",
            resolve_url=resolve_url,
            build_payload=build_payload,
            string_key="url",
        )

        assert "test_registry" in PROVIDERS
        spec = PROVIDERS["test_registry"]
        assert spec.name == "test_registry"
        assert spec.string_key == "url"
        assert spec.send is not None
        assert spec.async_send is not None
        cleanup_provider.append("test_registry")


def test_make_provider_sync_send_calls_post(cleanup_provider):
    """Provider send function calls post()."""

    def resolve_url(url=None):
        return "https://webhook.example.com"

    def build_payload(message, **kwargs):
        return {"text": message.text}

    with patch("chirppy.providers.factory.post") as mock_post:
        send, _ = make_provider(
            "test_post_call",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        msg = Message(text="Hello")
        send(msg)

        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert call_args[0][0] == "https://webhook.example.com"
        assert call_args[1]["json"] == {"text": "Hello"}
        cleanup_provider.append("test_post_call")


@pytest.mark.asyncio
async def test_make_provider_async_send_calls_post_async(cleanup_provider):
    """Provider async_send function calls post_async()."""

    def resolve_url(url=None):
        return "https://webhook.example.com"

    def build_payload(message, **kwargs):
        return {"text": message.text}

    with patch("chirppy.providers.factory.post_async") as mock_post_async:
        mock_post_async.return_value = None
        _, async_send = make_provider(
            "test_post_async_call",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        msg = Message(text="Hello")
        await async_send(msg)

        mock_post_async.assert_called_once()
        cleanup_provider.append("test_post_async_call")


def test_make_provider_normalizes_message_string(cleanup_provider):
    """Provider converts string input to Message."""

    def resolve_url(url=None):
        return "https://example.com"

    payload_received = []

    def build_payload(message, **kwargs):
        assert isinstance(message, Message)
        payload_received.append(message)
        return {"text": message.text}

    with patch("chirppy.providers.factory.post"):
        send, _ = make_provider(
            "test_normalize",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        send("String input")  # String, not Message object
        assert len(payload_received) == 1
        assert isinstance(payload_received[0], Message)
        assert payload_received[0].text == "String input"
        cleanup_provider.append("test_normalize")


def test_make_provider_passes_kwargs_to_resolve_url(cleanup_provider):
    """Provider passes kwargs to resolve_url()."""

    resolve_url_calls = []

    def resolve_url(url=None, **kwargs):
        resolve_url_calls.append((url, kwargs))
        return url or "https://default.com"

    def build_payload(message, **kwargs):
        return {}

    with patch("chirppy.providers.factory.post"):
        send, _ = make_provider(
            "test_url_kwargs",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        msg = Message(text="Test")
        send(msg, url="https://custom.example.com", extra="value")

        assert len(resolve_url_calls) == 1
        url, kwargs = resolve_url_calls[0]
        assert url == "https://custom.example.com"
        cleanup_provider.append("test_url_kwargs")


def test_make_provider_passes_kwargs_to_build_payload(cleanup_provider):
    """Provider passes kwargs to build_payload()."""

    payload_calls = []

    def resolve_url(url=None):
        return "https://example.com"

    def build_payload(message, title=None, **kwargs):
        payload_calls.append({"message": message, "title": title, "kwargs": kwargs})
        return {}

    with patch("chirppy.providers.factory.post"):
        send, _ = make_provider(
            "test_payload_kwargs",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        msg = Message(text="Test")
        send(msg, title="Custom Title", extra="value")

        assert len(payload_calls) == 1
        assert payload_calls[0]["title"] == "Custom Title"
        cleanup_provider.append("test_payload_kwargs")


def test_make_provider_calls_resolve_url_first(cleanup_provider):
    """Provider resolves URL before building payload."""

    call_order = []

    def resolve_url(url=None):
        call_order.append("resolve_url")
        return "https://example.com"

    def build_payload(message, **kwargs):
        call_order.append("build_payload")
        return {}

    with patch("chirppy.providers.factory.post"):
        send, _ = make_provider(
            "test_order",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        send("Test")

        # Verify order: resolve_url should be called first
        assert call_order == ["resolve_url", "build_payload"]
        cleanup_provider.append("test_order")


def test_make_provider_default_timeout(cleanup_provider):
    """Provider uses default timeout if not specified."""

    with patch("chirppy.providers.factory.post") as mock_post:

        def resolve_url(url=None):
            return "https://example.com"

        def build_payload(message, **kwargs):
            return {}

        send, _ = make_provider(
            "test_timeout",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        send("Test")

        # Check that default timeout was passed
        call_kwargs = mock_post.call_args[1]
        assert "timeout" in call_kwargs
        cleanup_provider.append("test_timeout")


def test_make_provider_custom_timeout(cleanup_provider):
    """Provider respects custom timeout."""

    with patch("chirppy.providers.factory.post") as mock_post:

        def resolve_url(url=None):
            return "https://example.com"

        def build_payload(message, **kwargs):
            return {}

        send, _ = make_provider(
            "test_custom_timeout",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        send("Test", timeout=30.0)

        call_kwargs = mock_post.call_args[1]
        assert call_kwargs["timeout"] == 30.0
        cleanup_provider.append("test_custom_timeout")


@pytest.mark.parametrize(
    "url",
    [
        "https://webhook1.example.com",
        "https://webhook2.example.com",
        "https://custom.webhook.io/notify",
    ],
)
def test_make_provider_url_variants(cleanup_provider, url):
    """Provider handles various webhook URLs."""

    def resolve_url(custom_url=None):
        return custom_url or "https://default.example.com"

    def build_payload(message, **kwargs):
        return {"text": message.text}

    with patch("chirppy.providers.factory.post") as mock_post:
        send, _ = make_provider(
            f"test_url_variant_{hash(url)}",
            resolve_url=resolve_url,
            build_payload=build_payload,
        )

        msg = Message(text="Test")
        send(msg, custom_url=url)

        call_args = mock_post.call_args
        assert call_args[0][0] == url
        cleanup_provider.append(f"test_url_variant_{hash(url)}")
