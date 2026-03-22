"""Tests for chirppy.models module."""

import pytest

from chirppy.models import Message


def test_message_creation_text_only():
    """Message can be created with text only."""
    msg = Message(text="Hello")
    assert msg.text == "Hello"
    assert msg.title is None
    assert msg.metadata == {}


def test_message_creation_with_title():
    """Message can be created with text and title."""
    msg = Message(text="Body", title="Subject")
    assert msg.text == "Body"
    assert msg.title == "Subject"
    assert msg.metadata == {}


def test_message_creation_with_metadata():
    """Message can be created with metadata."""
    meta = {"priority": "high", "tag": "urgent"}
    msg = Message(text="Body", title="Subject", metadata=meta)
    assert msg.metadata == meta
    assert msg.metadata["priority"] == "high"


def test_message_metadata_mutable():
    """Message metadata can be modified after creation."""
    msg = Message(text="Test")
    msg.metadata["key"] = "value"
    assert msg.metadata["key"] == "value"


@pytest.mark.parametrize(
    "text,title,metadata",
    [
        ("simple", None, {}),
        ("text", "title", {}),
        ("text", "title", {"key": "value"}),
        ("multiline\ntext", None, {}),
        ("unicode: 你好", "emoji: 😀", {"lang": "zh"}),
    ],
)
def test_message_variants(text, title, metadata):
    """Message creation with various content types."""
    msg = Message(text=text, title=title, metadata=metadata)
    assert msg.text == text
    assert msg.title == title
    assert msg.metadata == metadata


def test_message_empty_text():
    """Message accepts empty text."""
    msg = Message(text="")
    assert msg.text == ""


def test_message_none_title():
    """Explicitly None title is handled."""
    msg = Message(text="Test", title=None)
    assert msg.title is None
