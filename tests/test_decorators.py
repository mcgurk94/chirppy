"""Tests for chirppy.providers.decorators module."""

import pytest

from chirppy.models import Message
from chirppy.providers.decorators import normalise_message, register_async, register_sync
from chirppy.providers.registry import PROVIDERS


def test_normalise_message_with_message_object():
    """Decorator passes Message object unchanged."""

    @normalise_message
    def handler(message):
        return message

    msg = Message(text="Test")
    result = handler(msg)
    assert result is msg


def test_normalise_message_with_string():
    """Decorator converts string to Message object."""

    @normalise_message
    def handler(message):
        return message

    result = handler("Test string")
    assert isinstance(result, Message)
    assert result.text == "Test string"


def test_normalise_message_preserves_function_metadata():
    """Decorator preserves original function name and docstring."""

    @normalise_message
    def my_handler(message):
        """My handler docstring."""
        return message

    assert my_handler.__name__ == "my_handler"
    assert "My handler docstring" in my_handler.__doc__


def test_normalise_message_with_kwargs():
    """Decorator works with functions that accept kwargs."""

    @normalise_message
    def handler(message, title=None, **kwargs):
        return {"message": message, "title": title, "kwargs": kwargs}

    result = handler("Text", title="Title", extra="value")
    assert isinstance(result["message"], Message)
    assert result["title"] == "Title"
    assert result["kwargs"] == {"extra": "value"}


@pytest.mark.parametrize(
    "input_value",
    [
        "simple string",
        "multi\nline\ntext",
        "unicode: 你好😀",
        "",
    ],
)
def test_normalise_message_string_variants(input_value):
    """Decorator handles various string inputs."""

    @normalise_message
    def handler(message):
        return message

    result = handler(input_value)
    assert isinstance(result, Message)
    assert result.text == input_value


def test_register_sync_decorator():
    """register_sync decorator registers sync function."""
    test_provider_name = "test_sync_provider"

    @register_sync(test_provider_name, string_key="url")
    def send_func(message):
        return "sent"

    assert test_provider_name in PROVIDERS
    spec = PROVIDERS[test_provider_name]
    assert spec.name == test_provider_name
    assert spec.send is send_func
    assert spec.string_key == "url"

    # Cleanup
    del PROVIDERS[test_provider_name]


def test_register_async_decorator():
    """register_async decorator registers async function."""
    test_provider_name = "test_async_provider"

    @register_sync(test_provider_name)
    def send_func(message):
        return "sent"

    @register_async(test_provider_name)
    async def async_send_func(message):
        return "sent"

    assert test_provider_name in PROVIDERS
    spec = PROVIDERS[test_provider_name]
    assert spec.async_send is async_send_func

    # Cleanup
    del PROVIDERS[test_provider_name]


def test_register_without_string_key():
    """register_sync works without string_key parameter."""
    test_provider_name = "test_no_key_provider"

    @register_sync(test_provider_name)
    def send_func(message):
        return "sent"

    spec = PROVIDERS[test_provider_name]
    assert spec.string_key is None

    # Cleanup
    del PROVIDERS[test_provider_name]


def test_normalise_message_with_message_title():
    """Message created from string has no title."""

    @normalise_message
    def handler(message):
        return message

    result = handler("Text")
    assert result.title is None
    assert result.text == "Text"


def test_normalise_message_multiple_calls():
    """Decorator works consistently across multiple calls."""

    @normalise_message
    def handler(message):
        return message

    result1 = handler("Text1")
    result2 = handler("Text2")
    msg = Message(text="Text3")
    result3 = handler(msg)

    assert result1.text == "Text1"
    assert result2.text == "Text2"
    assert result3 is msg
