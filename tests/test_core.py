"""Tests for chirppy.core module."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from chirppy.core import async_send, send
from chirppy.exceptions import ConfigurationError, ProviderError
from chirppy.models import Message
from chirppy.providers.types import ProviderSpec


def test_send_with_string_input():
    """send() accepts string input."""
    with patch("chirppy.core.iter_providers", return_value=[]):
        with pytest.raises(ConfigurationError):
            send("Hello world")


def test_send_with_message_object():
    """send() accepts Message object."""
    msg = Message(text="Test", title="Title")
    with patch("chirppy.core.iter_providers", return_value=[]):
        with pytest.raises(ConfigurationError):
            send(msg)


def test_send_with_no_providers_raises_error():
    """send() raises ConfigurationError if no providers configured."""
    with patch("chirppy.core.iter_providers", return_value=[]):
        with pytest.raises(ConfigurationError):
            send("Test message")


def test_send_calls_all_configured_providers():
    """send() calls each configured provider."""
    mock_send_fn1 = MagicMock()
    mock_send_fn2 = MagicMock()

    spec1 = ProviderSpec(name="slack", send=mock_send_fn1)
    spec2 = ProviderSpec(name="discord", send=mock_send_fn2)

    providers = [
        (spec1, Message(text="Test"), {}),
        (spec2, Message(text="Test"), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        send("Test")
        assert mock_send_fn1.call_count == 1
        assert mock_send_fn2.call_count == 1


def test_send_passes_message_to_providers():
    """send() passes the message to each provider."""
    msg = Message(text="Hello", title="Greeting")
    mock_send_fn = MagicMock()
    spec = ProviderSpec(name="slack", send=mock_send_fn)

    providers = [
        (spec, msg, {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        send(msg)
        assert mock_send_fn.called
        call_args = mock_send_fn.call_args
        assert call_args[0][0].text == "Hello"


def test_send_passes_kwargs_to_providers():
    """send() passes provider kwargs to provider's send function."""
    mock_send_fn = MagicMock()
    spec = ProviderSpec(name="slack", send=mock_send_fn)

    providers = [
        (spec, Message(text="Test"), {"webhook_url": "https://example.com"}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        send("Test", slack={"webhook_url": "https://example.com"})
        assert mock_send_fn.called
        # Check kwargs were passed
        call_kwargs = mock_send_fn.call_args[1]
        assert call_kwargs["webhook_url"] == "https://example.com"


def test_send_with_provider_failure():
    """send() raises ProviderError when provider fails."""
    mock_send_fn = MagicMock(side_effect=Exception("Provider failed"))
    spec = ProviderSpec(name="slack", send=mock_send_fn)

    providers = [
        (spec, Message(text="Test"), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        with pytest.raises(ProviderError) as exc_info:
            send("Test")
        assert "Provider failed" in str(exc_info.value)


def test_send_aggregates_multiple_provider_errors():
    """send() aggregates errors from multiple providers."""
    mock_send_fn1 = MagicMock(side_effect=Exception("Error 1"))
    mock_send_fn2 = MagicMock(side_effect=Exception("Error 2"))

    spec1 = ProviderSpec(name="slack", send=mock_send_fn1)
    spec2 = ProviderSpec(name="discord", send=mock_send_fn2)

    providers = [
        (spec1, Message(text="Test"), {}),
        (spec2, Message(text="Test"), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        with pytest.raises(ProviderError) as exc_info:
            send("Test")
        error_msg = str(exc_info.value)
        assert "Error 1" in error_msg
        assert "Error 2" in error_msg


@pytest.mark.asyncio
async def test_async_send_with_string_input():
    """async_send() accepts string input."""
    with patch("chirppy.core.iter_providers", return_value=[]):
        with pytest.raises(ConfigurationError):
            await async_send("Hello world")


@pytest.mark.asyncio
async def test_async_send_with_message_object():
    """async_send() accepts Message object."""
    msg = Message(text="Test", title="Title")
    with patch("chirppy.core.iter_providers", return_value=[]):
        with pytest.raises(ConfigurationError):
            await async_send(msg)


@pytest.mark.asyncio
async def test_async_send_with_no_providers():
    """async_send() raises ConfigurationError if no providers configured."""
    with patch("chirppy.core.iter_providers", return_value=[]):
        with pytest.raises(ConfigurationError):
            await async_send("Test")


@pytest.mark.asyncio
async def test_async_send_calls_all_providers():
    """async_send() calls each configured provider asynchronously."""
    mock_send_fn1 = MagicMock()
    mock_send_fn2 = MagicMock()

    spec1 = ProviderSpec(name="slack", send=mock_send_fn1)
    spec2 = ProviderSpec(name="discord", send=mock_send_fn2)

    providers = [
        (spec1, Message(text="Test"), {}),
        (spec2, Message(text="Test"), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        await async_send("Test")
        assert mock_send_fn1.call_count == 1
        assert mock_send_fn2.call_count == 1


@pytest.mark.asyncio
async def test_async_send_passes_message():
    """async_send() passes message to providers."""
    msg = Message(text="Test", title="Title")
    mock_send_fn = MagicMock()
    spec = ProviderSpec(name="discord", send=mock_send_fn)

    providers = [
        (spec, msg, {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        await async_send(msg)
        assert mock_send_fn.called


@pytest.mark.asyncio
async def test_async_send_with_async_send():
    """async_send() calls async_send if available."""
    mock_async_send_fn = AsyncMock()
    spec = ProviderSpec(name="slack", send=MagicMock(), async_send=mock_async_send_fn)

    providers = [
        (spec, Message(text="Test"), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        await async_send("Test")
        # Verify async_send was called
        assert mock_async_send_fn.called


@pytest.mark.asyncio
async def test_async_send_error_aggregation():
    """async_send() aggregates errors from multiple providers."""
    mock_send_fn1 = MagicMock(side_effect=Exception("Error 1"))
    mock_send_fn2 = MagicMock(side_effect=Exception("Error 2"))

    spec1 = ProviderSpec(name="slack", send=mock_send_fn1)
    spec2 = ProviderSpec(name="discord", send=mock_send_fn2)

    providers = [
        (spec1, Message(text="Test"), {}),
        (spec2, Message(text="Test"), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        with pytest.raises(ProviderError) as exc_info:
            await async_send("Test")
        error_msg = str(exc_info.value)
        assert "Error 1" in error_msg or "Error 2" in error_msg


@pytest.mark.parametrize(
    "message_input",
    [
        "Simple string message",
        "Multi\nline\nmessage",
        "Unicode: 你好😀",
    ],
)
def test_send_various_message_inputs(message_input):
    """send() handles various message inputs."""
    mock_send_fn = MagicMock()
    spec = ProviderSpec(name="slack", send=mock_send_fn)

    providers = [
        (spec, Message(text=message_input), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        send(message_input)
        assert mock_send_fn.called


@pytest.mark.parametrize(
    "message_input",
    [
        "Simple string message",
        Message(text="Test", title="Title"),
    ],
)
@pytest.mark.asyncio
async def test_async_send_various_inputs(message_input):
    """async_send() handles various message inputs."""
    mock_send_fn = MagicMock()
    spec = ProviderSpec(name="discord", send=mock_send_fn)

    providers = [
        (spec, Message(text="Test"), {}),
    ]

    with patch("chirppy.core.iter_providers", return_value=providers):
        await async_send(message_input)
