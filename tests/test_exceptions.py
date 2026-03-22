"""Tests for chirppy.exceptions module."""

import pytest

from chirppy.exceptions import (
    ChirppyError,
    ConfigurationError,
    DeliveryError,
    ProviderError,
    RetryableDeliveryError,
)


def test_chirppy_error_is_exception():
    """ChirppyError inherits from Exception."""
    assert issubclass(ChirppyError, Exception)


def test_configuration_error_inherits():
    """ConfigurationError inherits from ChirppyError."""
    assert issubclass(ConfigurationError, ChirppyError)


def test_provider_error_inherits():
    """ProviderError inherits from ChirppyError."""
    assert issubclass(ProviderError, ChirppyError)


def test_delivery_error_inherits():
    """DeliveryError inherits from ChirppyError."""
    assert issubclass(DeliveryError, ChirppyError)


def test_retryable_delivery_error_inherits():
    """RetryableDeliveryError inherits from DeliveryError."""
    assert issubclass(RetryableDeliveryError, DeliveryError)


def test_exception_message():
    """Exception message is preserved."""
    msg = "Configuration is missing"
    exc = ConfigurationError(msg)
    assert str(exc) == msg


@pytest.mark.parametrize(
    "exception_class,message",
    [
        (ChirppyError, "Generic error"),
        (ConfigurationError, "Missing webhook URL"),
        (ProviderError, "Provider failed"),
        (DeliveryError, "HTTP 400 Bad Request"),
        (RetryableDeliveryError, "HTTP 500 Internal Server Error"),
    ],
)
def test_exception_raising(exception_class, message):
    """Each exception type can be raised with a message."""
    with pytest.raises(exception_class) as exc_info:
        raise exception_class(message)
    assert str(exc_info.value) == message


def test_retryable_is_delivery_error():
    """RetryableDeliveryError can be caught as DeliveryError."""
    with pytest.raises(DeliveryError):
        raise RetryableDeliveryError("Retryable error")


def test_exception_no_message():
    """Exceptions can be created without a message."""
    exc = ChirppyError()
    assert str(exc) == ""
