"""Tests for chirppy.utils.call module."""

import pytest

from chirppy.utils.call import call_with_relevant_kwargs


def func_no_kwargs(a, b):
    """Function with explicit parameters, no **kwargs."""
    return a + b


def func_with_kwargs(a, b=2, **kwargs):
    """Function with explicit parameters and **kwargs."""
    return {"a": a, "b": b, "kwargs": kwargs}


def func_required_only(x):
    """Function with only required parameters."""
    return x


def func_default_only(x=10, y=20):
    """Function with only default parameters."""
    return x + y


def test_pass_relevant_kwargs_exact_match():
    """Only relevant kwargs are passed to function without **kwargs."""
    result = call_with_relevant_kwargs(func_no_kwargs, a=1, b=2, c=3)
    assert result == 3  # c is ignored


def test_all_kwargs_passed_to_kwargs_accepting_function():
    """All kwargs passed to function that accepts **kwargs."""
    result = call_with_relevant_kwargs(func_with_kwargs, a=1, b=2, c=3, d=4)
    assert result["a"] == 1
    assert result["b"] == 2
    assert result["kwargs"] == {"c": 3, "d": 4}


def test_ignore_irrelevant_kwargs_without_kwargs_param():
    """Irrelevant kwargs ignored for functions without **kwargs."""
    result = call_with_relevant_kwargs(func_no_kwargs, a=5, b=10, unused=999)
    assert result == 15  # unused=999 ignored


def test_required_parameter_missing_raises():
    """Raises TypeError if required parameter is missing."""
    with pytest.raises(TypeError):
        call_with_relevant_kwargs(func_required_only)  # x not provided


def test_default_parameters():
    """Default parameters used when not provided."""
    result = call_with_relevant_kwargs(func_default_only, y=30)
    assert result == 40  # x defaults to 10, y=30


@pytest.mark.parametrize(
    "func,kwargs,expected",
    [
        (func_required_only, {"x": 5}, 5),
        (func_required_only, {"x": 5, "y": 10}, 5),  # y ignored
        (func_default_only, {}, 30),  # defaults
        (func_default_only, {"x": 1}, 21),
        (func_default_only, {"x": 1, "y": 2}, 3),
    ],
)
def test_call_with_various_signatures(func, kwargs, expected):
    """Test with various function signatures and kwargs combinations."""
    result = call_with_relevant_kwargs(func, **kwargs)
    assert result == expected
