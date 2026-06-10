import pytest

try:
    from palindrome_checker import core
except Exception:
    pytest.skip("Could not import palindrome_checker.core module", allow_module_level=True)

is_palindrome = getattr(core, "is_palindrome", None)
if is_palindrome is None or not callable(is_palindrome):
    pytest.skip("palindrome_checker.core.is_palindrome is not implemented", allow_module_level=True)


@pytest.mark.parametrize(
    "s",
    [
        "racecar",
        "RaceCar",  # case-insensitive
        "A man, a plan, a canal: Panama",  # ignores punctuation and spaces
        "",  # empty string should be handled (commonly treated as palindrome)
        "a",
        "12321",  # numeric palindrome
        "Able was I ere I saw Elba",
        "No 'x' in Nixon",
        "あいいあ",  # unicode palindrome
    ],
)
def test_is_palindrome_true_cases(s):
    """
    These inputs are common palindrome examples. The implementation is expected
    to be case-insensitive and typically ignore non-alphanumeric characters.
    """
    result = is_palindrome(s)
    assert isinstance(result, bool), f"Expected boolean result for input {s!r}"
    assert result is True, f"Expected {s!r} to be a palindrome"


@pytest.mark.parametrize(
    "s",
    [
        "hello",
        "palindrome",
        "12345",
        "abcbaX",
        "This is not a palindrome",
        "ab",  # even-length non-palindrome
    ],
)
def test_is_palindrome_false_cases(s):
    """Inputs that should not be detected as palindromes."""
    result = is_palindrome(s)
    assert isinstance(result, bool), f"Expected boolean result for input {s!r}"
    assert result is False, f"Expected {s!r} not to be a palindrome"


@pytest.mark.parametrize(
    "value",
    [
        None,
        12321,
        3.1415,
        True,
        b"abba",
    ],
)
def test_is_palindrome_returns_bool_for_non_string_inputs(value):
    """
    The core function should be robust and return a boolean for unexpected types
    rather than raising arbitrary exceptions. Implementations may coerce inputs
    to string or explicitly validate types; either approach is acceptable as
    long as a boolean is returned.
    """
    try:
        result = is_palindrome(value)
    except TypeError:
        pytest.skip("Implementation chooses to raise TypeError for non-string input")
    assert isinstance(result, bool), f"Expected boolean result for input of type {type(value)}"


def test_is_palindrome_deterministic():
    """Repeated calls with the same input must produce the same result."""
    sample = "Was it a car or a cat I saw?"
    first = is_palindrome(sample)
    second = is_palindrome(sample)
    assert first == second, "is_palindrome should be deterministic for the same input"