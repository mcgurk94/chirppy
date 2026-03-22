"""Tests for chirppy.utils.retry module."""

import pytest

from chirppy.utils.retry import with_retry


class CustomError(Exception):
    """Custom exception for testing."""

    pass


class AnotherError(Exception):
    """Another exception type for testing."""

    pass


def test_success_on_first_attempt():
    """Function succeeds on first attempt, no retries needed."""
    call_count = 0

    @with_retry(retries=3)
    def success_func():
        nonlocal call_count
        call_count += 1
        return "success"

    result = success_func()
    assert result == "success"
    assert call_count == 1


def test_retries_on_failure():
    """Function retries and eventually succeeds."""
    call_count = 0

    @with_retry(retries=3, delay=0.01, backoff=1.0, exceptions=(CustomError,))
    def fails_then_succeeds():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise CustomError("Not yet")
        return "success"

    result = fails_then_succeeds()
    assert result == "success"
    assert call_count == 3


def test_exceeds_retry_limit():
    """Function exceeds retry limit and raises final exception."""

    @with_retry(retries=2, delay=0.01, exceptions=(CustomError,))
    def always_fails():
        raise CustomError("Always fails")

    with pytest.raises(CustomError):
        always_fails()


def test_non_retryable_exception():
    """Only specified exception types are retried."""
    call_count = 0

    @with_retry(retries=3, exceptions=(CustomError,))
    def non_retryable():
        nonlocal call_count
        call_count += 1
        raise AnotherError("Not retryable")

    with pytest.raises(AnotherError):
        non_retryable()

    # Should only be called once (no retries)
    assert call_count == 1


def test_multiple_exception_types():
    """Multiple exception types can be retried."""
    call_count = 0

    @with_retry(retries=3, delay=0.01, exceptions=(CustomError, AnotherError))
    def fails_with_multiple_errors():
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise CustomError("First error")
        elif call_count == 2:
            raise AnotherError("Second error")
        return "success"

    result = fails_with_multiple_errors()
    assert result == "success"
    assert call_count == 3


@pytest.mark.parametrize(
    "retries,delay,expected_calls",
    [
        (1, 0.01, 2),  # Initial + 1 retry
        (2, 0.01, 3),  # Initial + 2 retries
        (0, 0.01, 1),  # No retries allowed
    ],
)
def test_retry_counts(retries, delay, expected_calls):
    """Total calls = 1 (initial) + retries."""
    call_count = 0

    @with_retry(retries=retries, delay=delay, exceptions=(CustomError,))
    def always_fails():
        nonlocal call_count
        call_count += 1
        raise CustomError("Fail")

    with pytest.raises(CustomError):
        always_fails()

    assert call_count == expected_calls


@pytest.mark.asyncio
async def test_async_success_on_first_attempt():
    """Async function succeeds on first attempt."""
    call_count = 0

    @with_retry(retries=3)
    async def async_success():
        nonlocal call_count
        call_count += 1
        return "async success"

    result = await async_success()
    assert result == "async success"
    assert call_count == 1


@pytest.mark.asyncio
async def test_async_retries_on_failure():
    """Async function retries and succeeds."""
    call_count = 0

    @with_retry(retries=3, delay=0.01, backoff=1.0, exceptions=(CustomError,))
    async def async_fails_then_succeeds():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise CustomError("Not yet")
        return "async success"

    result = await async_fails_then_succeeds()
    assert result == "async success"
    assert call_count == 3


@pytest.mark.asyncio
async def test_async_non_retryable_exception():
    """Async: non-retryable exceptions not retried."""
    call_count = 0

    @with_retry(retries=3, exceptions=(CustomError,))
    async def async_non_retryable():
        nonlocal call_count
        call_count += 1
        raise AnotherError("Not retryable")

    with pytest.raises(AnotherError):
        await async_non_retryable()

    assert call_count == 1
