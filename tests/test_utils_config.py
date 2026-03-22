"""Tests for chirppy.utils.config module."""

import pytest

from chirppy.exceptions import ConfigurationError
from chirppy.utils.config import resolve_from_env


def test_resolve_explicit_value(clean_env):
    """Explicit value takes precedence."""
    result = resolve_from_env("explicit_value", "UNUSED_ENV_VAR")
    assert result == "explicit_value"


def test_resolve_from_environment(clean_env):
    """Value resolved from environment variable."""
    clean_env.setenv("TEST_VAR", "env_value")
    result = resolve_from_env(None, "TEST_VAR")
    assert result == "env_value"


def test_explicit_value_precedes_env(clean_env):
    """Explicit value takes precedence over environment variable."""
    clean_env.setenv("TEST_VAR", "env_value")
    result = resolve_from_env("explicit", "TEST_VAR")
    assert result == "explicit"


def test_missing_value_and_env(clean_env):
    """ConfigurationError raised when both value and env var missing."""
    with pytest.raises(ConfigurationError) as exc_info:
        resolve_from_env(None, "MISSING_VAR")
    assert "MISSING_VAR" in str(exc_info.value)
    assert "could not be resolved" in str(exc_info.value)


def test_empty_string_is_falsy(clean_env):
    """Empty string is treated as falsy, falls back to env var."""
    clean_env.setenv("TEST_VAR", "env_value")
    result = resolve_from_env("", "TEST_VAR")
    assert result == "env_value"


def test_error_message_contains_env_var_name(clean_env):
    """Error message includes the environment variable name."""
    with pytest.raises(ConfigurationError) as exc_info:
        resolve_from_env(None, "MY_WEBHOOK_URL")
    error_msg = str(exc_info.value)
    assert "MY_WEBHOOK_URL" in error_msg


@pytest.mark.parametrize(
    "explicit,env_value,expected",
    [
        ("explicit", None, "explicit"),
        (None, "from_env", "from_env"),
        ("explicit", "from_env", "explicit"),
        ("value123", "ignored", "value123"),
    ],
)
def test_resolve_precedence(clean_env, explicit, env_value, expected):
    """Test various resolution precedence scenarios."""
    if env_value:
        clean_env.setenv("TEST_VAR", env_value)
    result = resolve_from_env(explicit, "TEST_VAR")
    assert result == expected
