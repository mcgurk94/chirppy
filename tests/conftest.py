"""Shared fixtures and configuration for tests."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import Response

from chirppy.models import Message


@pytest.fixture
def message_basic():
    """Basic message with text only."""
    return Message(text="Test message")


@pytest.fixture
def message_with_title():
    """Message with text and title."""
    return Message(text="Test message body", title="Test Title")


@pytest.fixture
def message_with_metadata():
    """Message with metadata."""
    return Message(
        text="Test message", title="Title", metadata={"key": "value", "priority": "high"}
    )


@pytest.fixture(
    params=[
        Message(text="Text only"),
        Message(text="Text", title="Title"),
        Message(text="Text", title="Title", metadata={"x": 1}),
    ]
)
def message_variants(request):
    """Parametrized fixture for various message configurations."""
    return request.param


@pytest.fixture
def mock_response_success():
    """HTTP 200 response."""
    response = MagicMock(spec=Response)
    response.status_code = 200
    response.text = "Success"
    return response


@pytest.fixture
def mock_response_server_error():
    """HTTP 500 response (retryable)."""
    response = MagicMock(spec=Response)
    response.status_code = 500
    response.text = "Internal Server Error"
    return response


@pytest.fixture
def mock_response_client_error():
    """HTTP 400 response (non-retryable)."""
    response = MagicMock(spec=Response)
    response.status_code = 400
    response.text = "Bad Request"
    return response


@pytest.fixture
def mock_httpx_client(mock_response_success):
    """Mock httpx.Client for synchronous requests."""
    with patch("chirppy.utils.http.httpx.post") as mock_post:
        mock_post.return_value = mock_response_success
        yield mock_post


@pytest.fixture
def mock_httpx_async_client(mock_response_success):
    """Mock httpx.AsyncClient for asynchronous requests."""
    with patch("chirppy.utils.http.httpx.AsyncClient") as mock_client_class:
        mock_instance = AsyncMock()
        mock_instance.post = AsyncMock(return_value=mock_response_success)
        mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_instance.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def clean_env(monkeypatch):
    """Clean environment variables to avoid test pollution."""
    monkeypatch.delenv("CHIRPPY_SLACK_WEBHOOK", raising=False)
    monkeypatch.delenv("CHIRPPY_DISCORD_WEBHOOK", raising=False)
    monkeypatch.delenv("CHIRPPY_TELEGRAM_TOKEN", raising=False)
    monkeypatch.delenv("CHIRPPY_TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.delenv("CHIRPPY_CUSTOM_WEBHOOK", raising=False)
    return monkeypatch


@pytest.fixture
def webhook_env(monkeypatch):
    """Set typical webhook environment variables."""
    monkeypatch.setenv("CHIRPPY_SLACK_WEBHOOK", "https://hooks.slack.com/services/test")
    monkeypatch.setenv("CHIRPPY_DISCORD_WEBHOOK", "https://discordapp.com/api/webhooks/test")
    monkeypatch.setenv("CHIRPPY_CUSTOM_WEBHOOK", "https://custom.example.com/webhook")
    return monkeypatch


@pytest.fixture
def telegram_env(monkeypatch):
    """Set Telegram environment variables."""
    monkeypatch.setenv("CHIRPPY_TELEGRAM_TOKEN", "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11")
    monkeypatch.setenv("CHIRPPY_TELEGRAM_CHAT_ID", "987654321")
    return monkeypatch


@pytest.fixture
def all_env(webhook_env, telegram_env):
    """Set all provider environment variables."""
    return webhook_env


@pytest.fixture
def sample_payloads():
    """Collection of sample payloads for different providers."""
    return {
        "discord": {"content": "Test message"},
        "slack": {"text": "Test message"},
        "telegram": {
            "chat_id": "987654321",
            "text": "Test message",
            "parse_mode": "Markdown",
        },
        "custom": {"text": "Test message"},
    }
