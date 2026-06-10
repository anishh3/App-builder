"""
Core utilities for the Palindrome Checker application.

Provides functions to normalize input strings and determine whether a given
string is a palindrome. Normalization supports case folding and removal of
non-alphanumeric characters (useful for ignoring punctuation, spaces, etc.).
"""

from typing import Iterable
import unicodedata

__all__ = ["normalize_text", "is_palindrome"]


def _ensure_str(value: object) -> str:
    """Ensure the provided value is a string.

    Raises:
        TypeError: if value is not a str.
    """
    if not isinstance(value, str):
        raise TypeError(f"Expected a str, got {type(value).__name__!s}")
    return value


def normalize_text(
    text: str,
    *,
    ignore_case: bool = True,
    ignore_non_alphanumeric: bool = True,
    unicode_normalization: str = "NFC",
) -> str:
    """Return a normalized version of `text`.

    Normalization steps:
    - Optionally apply Unicode normalization (NFC, NFD, NFKC, NFKD). Default is "NFC".
    - Optionally case-fold the string for case-insensitive comparison (recommended).
    - Optionally remove characters that are not alphanumeric (keeps Unicode letters and digits).

    Args:
        text: Input string to normalize.
        ignore_case: If True, fold case using str.casefold().
        ignore_non_alphanumeric: If True, remove characters for which str.isalnum() is False.
        unicode_normalization: One of "NFC", "NFD", "NFKC", "NFKD" or None/empty string to skip.

    Returns:
        The normalized string.

    Raises:
        TypeError: If `text` is not a str.
        ValueError: If an invalid unicode_normalization form is provided.
    """
    text = _ensure_str(text)

    if unicode_normalization:
        norm_form = unicode_normalization.upper()
        valid_forms = {"NFC", "NFD", "NFKC", "NFKD"}
        if norm_form not in valid_forms:
            raise ValueError(
                "unicode_normalization must be one of 'NFC', 'NFD', 'NFKC', 'NFKD', or empty/None"
            )
        text = unicodedata.normalize(norm_form, text)

    if ignore_case:
        # casefold is stronger than lower and is recommended for caseless matching
        text = text.casefold()

    if ignore_non_alphanumeric:
        # Keep characters where isalnum() is True. This supports Unicode letters/digits.
        # Using a list comprehension is efficient and clear.
        text = "".join(ch for ch in text if ch.isalnum())

    return text


def is_palindrome(
    text: str,
    *,
    ignore_case: bool = True,
    ignore_non_alphanumeric: bool = True,
    unicode_normalization: str = "NFC",
) -> bool:
    """Check whether `text` is a palindrome.

    The check is done on the normalized text returned by normalize_text with the
    same parameters.

    Examples:
        is_palindrome("Able was I, ere I saw Elba") -> True
        is_palindrome("") -> True

    Args:
        text: Input string to check.
        ignore_case: If True, perform case-insensitive comparison.
        ignore_non_alphanumeric: If True, ignore spaces/punctuation in comparison.
        unicode_normalization: Unicode normalization form to apply during normalization.

    Returns:
        True if the normalized text reads the same forwards and backwards, False otherwise.

    Raises:
        TypeError: If `text` is not a str.
        ValueError: If an invalid unicode_normalization form is provided.
    """
    normalized = normalize_text(
        text,
        ignore_case=ignore_case,
        ignore_non_alphanumeric=ignore_non_alphanumeric,
        unicode_normalization=unicode_normalization,
    )

    # Two-pointer technique avoids creating a reversed copy of the string.
    left = 0
    right = len(normalized) - 1

    while left < right:
        if normalized[left] != normalized[right]:
            return False
        left += 1
        right -= 1

    return True