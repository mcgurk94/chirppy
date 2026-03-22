"""Tests for chirppy.utils.provider module."""

import pytest

from chirppy.exceptions import ConfigurationError
from chirppy.models import Message
from chirppy.providers.types import ProviderSpec
from chirppy.utils.provider import (
    _build_message,
    _is_enabled,
    _resolve_kwargs,
    _resolve_provider,
    iter_providers,
)


class TestIsEnabled:
    """Tests for _is_enabled function."""

    @pytest.mark.parametrize(
        "value,expected",
        [
            (True, True),
            (False, False),
            ({}, False),  # Empty dict is falsy
            ({"key": "value"}, True),
            ("", False),  # Empty string is falsy
            ("https://webhook.com", True),
            (None, False),
            (0, False),
            (1, True),
        ],
    )
    def test_is_enabled(self, value, expected):
        """Test _is_enabled with various input values."""
        assert _is_enabled(value) == expected


class TestResolveKwargs:
    """Tests for _resolve_kwargs function."""

    def test_true_value_returns_empty_dict(self):
        """True configuration returns empty dict."""
        result = _resolve_kwargs("slack", True)
        assert result == {}

    def test_dict_configuration_preserved(self):
        """Dict configuration is returned as-is."""
        config = {"webhook_url": "https://example.com", "title": "Alert"}
        result = _resolve_kwargs("slack", config)
        assert result == config

    def test_string_with_string_key(self):
        """String configuration maps to string_key."""
        result = _resolve_kwargs("discord", "https://discord.webhook.com", string_key="url")
        assert result == {"url": "https://discord.webhook.com"}

    def test_string_without_string_key_raises_error(self):
        """String without string_key support raises ConfigurationError."""
        with pytest.raises(ConfigurationError) as exc_info:
            _resolve_kwargs("telegram", "some_value", string_key=None)
        assert "string shorthand" in str(exc_info.value)

    def test_invalid_type_raises_error(self):
        """Invalid configuration type raises ConfigurationError."""
        with pytest.raises(ConfigurationError):
            _resolve_kwargs("slack", 12345)

    @pytest.mark.parametrize(
        "value,string_key,expected",
        [
            (True, None, {}),
            ({"url": "https://hook.com"}, None, {"url": "https://hook.com"}),
            ("https://hook.com", "url", {"url": "https://hook.com"}),
        ],
    )
    def test_resolve_kwargs_variants(self, value, string_key, expected):
        """Test _resolve_kwargs with various inputs."""
        result = _resolve_kwargs("test", value, string_key=string_key)
        assert result == expected


class TestResolveProvider:
    """Tests for _resolve_provider function."""

    def test_disabled_provider_returns_none(self):
        """Disabled provider returns None."""
        result = _resolve_provider("slack", False)
        assert result is None

    def test_empty_dict_disabled(self):
        """Empty dict (falsy) disables provider."""
        result = _resolve_provider("slack", {})
        assert result is None

    def test_unregistered_provider_returns_none(self):
        """Unregistered provider returns None."""
        result = _resolve_provider("nonexistent", True)
        assert result is None

    def test_enabled_registered_provider(self):
        """Enabled registered provider returns spec."""
        from chirppy.providers.registry import PROVIDERS

        # Create a mock provider
        spec = ProviderSpec(name="test", send=lambda m: None, string_key="url")
        PROVIDERS["test_resolve"] = spec

        result = _resolve_provider("test_resolve", True)
        assert result is spec

        # Cleanup
        del PROVIDERS["test_resolve"]


class TestBuildMessage:
    """Tests for _build_message function."""

    def test_no_message_override(self):
        """Without message override, returns original message."""
        original = Message(text="Original")
        provider_kwargs = {"title": "Custom"}

        result = _build_message(original, provider_kwargs)
        assert result is original
        assert result.text == "Original"

    def test_message_override_creates_new(self):
        """Message override creates new Message instance."""
        original = Message(text="Original", title="Original Title")
        provider_kwargs = {"message": "Overridden"}

        result = _build_message(original, provider_kwargs)
        assert result is not original
        assert result.text == "Overridden"
        assert result.title is None  # New message has no title

    def test_message_override_removed_from_kwargs(self):
        """Message key is removed from kwargs after building message."""
        original = Message(text="Original")
        provider_kwargs = {"message": "Overridden", "title": "Custom"}

        _build_message(original, provider_kwargs)
        assert "message" not in provider_kwargs
        assert provider_kwargs == {"title": "Custom"}

    @pytest.mark.parametrize(
        "override,expected_text",
        [
            ("New text", "New text"),
            ("", ""),
            ("Multi\nline", "Multi\nline"),
        ],
    )
    def test_message_override_variants(self, override, expected_text):
        """Test message override with various values."""
        original = Message(text="Original")
        provider_kwargs = {"message": override}

        result = _build_message(original, provider_kwargs)
        assert result.text == expected_text


class TestIterProviders:
    """Tests for iter_providers function."""

    def test_empty_kwargs(self):
        """Empty kwargs yields nothing."""
        msg = Message(text="Test")
        providers = list(iter_providers(msg, {}))
        assert providers == []

    def test_disabled_provider_skipped(self):
        """Disabled provider (False) is skipped."""
        from chirppy.providers.registry import PROVIDERS

        spec = ProviderSpec(name="test", send=lambda m: None)
        PROVIDERS["test_iter"] = spec

        msg = Message(text="Test")
        providers = list(iter_providers(msg, {"test_iter": False}))
        assert providers == []

        # Cleanup
        del PROVIDERS["test_iter"]

    def test_unregistered_provider_skipped(self):
        """Unregistered provider is skipped."""
        msg = Message(text="Test")
        providers = list(iter_providers(msg, {"nonexistent": True}))
        assert providers == []

    def test_yields_spec_message_kwargs(self):
        """Yields tuple of (spec, message, kwargs)."""
        from chirppy.providers.registry import PROVIDERS

        spec = ProviderSpec(name="test", send=lambda m: None, string_key="url")
        PROVIDERS["test_iter2"] = spec

        msg = Message(text="Test")
        config = {"test_iter2": {"text": "Custom"}}

        providers = list(iter_providers(msg, config))
        assert len(providers) == 1

        result_spec, result_msg, result_kwargs = providers[0]
        assert result_spec is spec
        assert result_msg is msg
        assert result_kwargs == {"text": "Custom"}

        # Cleanup
        del PROVIDERS["test_iter2"]

    @pytest.mark.parametrize(
        "config",
        [
            {"slack": True},
            {"slack": {"url": "https://example.com"}},
            {"discord": "https://discord.webhook.com"},
        ],
    )
    def test_iter_various_configs(self, config):
        """Test iter_providers with various configurations."""
        from chirppy.providers.registry import PROVIDERS

        # Register test providers for each config
        for provider_name in config.keys():
            if provider_name not in PROVIDERS:
                spec = ProviderSpec(
                    name=provider_name,
                    send=lambda m: None,
                    string_key="url" if provider_name == "discord" else None,
                )
                PROVIDERS[provider_name] = spec

        msg = Message(text="Test")
        providers = list(iter_providers(msg, config))

        # Verify we got the expected providers
        assert len(providers) > 0

        # Cleanup
        for provider_name in config.keys():
            if provider_name in PROVIDERS:
                del PROVIDERS[provider_name]
