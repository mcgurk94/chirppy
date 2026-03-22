"""Tests for chirppy.utils.http module."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from chirppy.exceptions import DeliveryError, RetryableDeliveryError
from chirppy.utils.http import post, post_async


@pytest.fixture(autouse=True)
def mock_retry_delays():
    """Mock sleep functions to speed up retry tests."""
    with patch("chirppy.utils.retry.time.sleep") as mock_sleep:
        with patch("chirppy.utils.retry.asyncio.sleep", new_callable=AsyncMock) as mock_async_sleep:
            yield mock_sleep, mock_async_sleep


@pytest.fixture
def mock_post_request(monkeypatch):
    """Mock httpx.post for sync requests."""
    with patch("chirppy.utils.http.httpx.post") as mock_fn:
        yield mock_fn


@pytest.fixture
def mock_async_request():
    """Mock httpx.AsyncClient for async requests."""
    with patch("chirppy.utils.http.httpx.AsyncClient") as mock_client_class:
        mock_instance = MagicMock()
        mock_post = AsyncMock()
        mock_instance.post = mock_post
        # Properly set up async context manager
        mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_instance.__aexit__ = AsyncMock(return_value=None)
        mock_client_class.return_value = mock_instance
        yield mock_post


def test_post_success(mock_post_request):
    """Successful POST returns response."""
    response = MagicMock()
    response.status_code = 200
    response.text = "OK"
    mock_post_request.return_value = response

    result = post("https://example.com", json={"key": "value"})

    assert result == response
    mock_post_request.assert_called_once()


def test_post_calls_httpx_with_params(mock_post_request):
    """POST passes correct parameters to httpx."""
    response = MagicMock()
    response.status_code = 200
    mock_post_request.return_value = response

    post("https://example.com/webhook", json={"msg": "test"}, timeout=5.0)

    mock_post_request.assert_called_once_with(
        "https://example.com/webhook",
        json={"msg": "test"},
        timeout=5.0,
    )


def test_post_status_400_raises_delivery_error(mock_post_request):
    """HTTP 400 raises DeliveryError (non-retryable)."""
    response = MagicMock()
    response.status_code = 400
    response.text = "Bad Request"
    mock_post_request.return_value = response

    with pytest.raises(DeliveryError) as exc_info:
        post("https://example.com", json={})

    assert "400" in str(exc_info.value)


def test_post_status_500_raises_retryable_error(mock_post_request):
    """HTTP 500 raises RetryableDeliveryError (retryable)."""
    response = MagicMock()
    response.status_code = 500
    response.text = "Server Error"
    mock_post_request.return_value = response

    with pytest.raises(RetryableDeliveryError):
        post("https://example.com", json={})


def test_post_status_503_raises_retryable_error(mock_post_request):
    """HTTP 503 raises RetryableDeliveryError (retryable)."""
    response = MagicMock()
    response.status_code = 503
    response.text = "Service Unavailable"
    mock_post_request.return_value = response

    with pytest.raises(RetryableDeliveryError):
        post("https://example.com", json={})


@pytest.mark.parametrize(
    "status_code,should_retry",
    [
        (200, False),  # OK
        (201, False),  # Created
        (204, False),  # No Content
        (400, False),  # Bad Request
        (401, False),  # Unauthorized
        (403, False),  # Forbidden
        (404, False),  # Not Found
        (500, True),  # Server Error
        (502, True),  # Bad Gateway
        (503, True),  # Service Unavailable
    ],
)
def test_post_status_codes(mock_post_request, status_code, should_retry):
    """Test various HTTP status codes."""
    response = MagicMock()
    response.status_code = status_code
    response.text = f"Status {status_code}"
    mock_post_request.return_value = response

    if status_code < 400:
        # Success
        result = post("https://example.com", json={})
        assert result == response
    elif status_code >= 500:
        # Retryable
        with pytest.raises(RetryableDeliveryError):
            post("https://example.com", json={})
    else:
        # Non-retryable error
        with pytest.raises(DeliveryError) as exc_info:
            post("https://example.com", json={})
        # Should not be RetryableDeliveryError
        assert not isinstance(exc_info.value, RetryableDeliveryError)


def test_post_error_message_includes_response_text(mock_post_request):
    """Error message includes response text for debugging."""
    response = MagicMock()
    response.status_code = 500
    response.text = "Database connection failed"
    mock_post_request.return_value = response

    with pytest.raises(RetryableDeliveryError) as exc_info:
        post("https://example.com", json={})

    error_msg = str(exc_info.value)
    assert "Database connection failed" in error_msg or "500" in error_msg


@pytest.mark.asyncio
async def test_post_async_success(mock_async_request):
    """Async POST returns response on success."""
    response = MagicMock()
    response.status_code = 200
    response.text = "OK"
    mock_async_request.return_value = response

    result = await post_async("https://example.com", json={"key": "value"})

    assert result == response
    mock_async_request.assert_called_once()


@pytest.mark.asyncio
async def test_post_async_calls_with_params(mock_async_request):
    """Async POST passes correct parameters."""
    response = MagicMock()
    response.status_code = 200
    mock_async_request.return_value = response

    await post_async("https://example.com/webhook", json={"msg": "test"}, timeout=10.0)

    mock_async_request.assert_called_once_with(
        "https://example.com/webhook",
        json={"msg": "test"},
        timeout=10.0,
    )


@pytest.mark.asyncio
async def test_post_async_status_400_raises_error(mock_async_request):
    """Async POST: HTTP 400 raises DeliveryError."""
    response = MagicMock()
    response.status_code = 400
    response.text = "Bad Request"
    mock_async_request.return_value = response

    with pytest.raises(DeliveryError):
        await post_async("https://example.com", json={})


@pytest.mark.asyncio
async def test_post_async_status_500_raises_retryable_error(mock_async_request):
    """Async POST: HTTP 500 raises RetryableDeliveryError."""
    response = MagicMock()
    response.status_code = 500
    response.text = "Server Error"
    mock_async_request.return_value = response

    with pytest.raises(RetryableDeliveryError):
        await post_async("https://example.com", json={})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status_code,should_retry",
    [
        (200, False),
        (400, False),
        (500, True),
        (503, True),
    ],
)
async def test_post_async_status_codes(mock_async_request, status_code, should_retry):
    """Test async POST with various status codes."""
    response = MagicMock()
    response.status_code = status_code
    response.text = f"Status {status_code}"
    mock_async_request.return_value = response

    if status_code < 400:
        result = await post_async("https://example.com", json={})
        assert result == response
    elif status_code >= 500:
        with pytest.raises(RetryableDeliveryError):
            await post_async("https://example.com", json={})
    else:
        with pytest.raises(DeliveryError):
            await post_async("https://example.com", json={})
