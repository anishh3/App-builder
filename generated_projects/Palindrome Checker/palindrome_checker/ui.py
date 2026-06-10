from typing import Tuple, Optional
import re

import streamlit as st

# Try to import core implementation if available. If not, we'll fall back to a local implementation.
try:
    from .core import is_palindrome as core_is_palindrome  # type: ignore
except Exception:
    core_is_palindrome = None  # type: ignore


def normalize_text(
    text: str,
    ignore_case: bool = True,
    ignore_spaces: bool = True,
    ignore_punctuation: bool = True,
) -> str:
    """
    Normalize text according to the selected options.
    - ignore_case: lowercases the text
    - ignore_spaces: removes all whitespace characters
    - ignore_punctuation: removes punctuation and symbols
    Returns the normalized string.
    """
    normalized = text

    if ignore_case:
        normalized = normalized.lower()

    if ignore_punctuation:
        # Remove punctuation and symbols. Keep letters and digits and whitespace for now.
        # \w includes underscore; remove underscores explicitly to avoid false matches.
        normalized = re.sub(r"[^\w\s]", "", normalized, flags=re.UNICODE)
        normalized = normalized.replace("_", "")

    if ignore_spaces:
        # Remove all whitespace characters (spaces, tabs, newlines, etc.)
        normalized = re.sub(r"\s+", "", normalized, flags=re.UNICODE)

    return normalized


def _call_core_is_palindrome(
    text: str,
    ignore_case: bool,
    ignore_spaces: bool,
    ignore_punctuation: bool,
) -> Optional[Tuple[bool, str]]:
    """
    Attempts to call a core.is_palindrome implementation with a few possible signatures.
    If successful, returns a tuple (is_palindrome, normalized_text) when possible.
    If core implementation cannot be used, returns None.
    """
    if core_is_palindrome is None:
        return None

    try:
        # Preferred signature: is_palindrome(text, ignore_case=..., ignore_spaces=..., ignore_punctuation=...)
        result = core_is_palindrome(
            text,
            ignore_case=ignore_case,
            ignore_spaces=ignore_spaces,
            ignore_punctuation=ignore_punctuation,
        )
        # If core returns a tuple (bool, normalized), handle it
        if isinstance(result, tuple) and len(result) >= 1:
            is_pal = bool(result[0])
            normalized = result[1] if len(result) > 1 else normalize_text(text, ignore_case, ignore_spaces, ignore_punctuation)
            return is_pal, normalized
        # If core returns a boolean only:
        if isinstance(result, bool):
            normalized = normalize_text(text, ignore_case, ignore_spaces, ignore_punctuation)
            return result, normalized
    except TypeError:
        # Try fallback signature: is_palindrome(normalized_text)
        try:
            normalized = normalize_text(text, ignore_case, ignore_spaces, ignore_punctuation)
            result2 = core_is_palindrome(normalized)
            if isinstance(result2, bool):
                return result2, normalized
            if isinstance(result2, tuple) and len(result2) >= 1:
                return bool(result2[0]), normalized
        except Exception:
            return None
    except Exception:
        return None

    return None


def evaluate_palindrome(
    text: str,
    ignore_case: bool = True,
    ignore_spaces: bool = True,
    ignore_punctuation: bool = True,
) -> Tuple[bool, str, str]:
    """
    Evaluate whether `text` is a palindrome under provided normalization settings.
    Returns (is_palindrome, normalized_text, reversed_normalized_text).
    """
    # Try to delegate to core implementation if available
    core_result = _call_core_is_palindrome(text, ignore_case, ignore_spaces, ignore_punctuation)
    if core_result is not None:
        is_pal, normalized = core_result
        reversed_normalized = normalized[::-1]
        return is_pal, normalized, reversed_normalized

    # Fallback: local implementation
    normalized = normalize_text(text, ignore_case, ignore_spaces, ignore_punctuation)
    reversed_normalized = normalized[::-1]
    return (normalized == reversed_normalized), normalized, reversed_normalized


def main() -> None:
    """
    Render the Streamlit user interface for the Palindrome Checker.
    """
    st.set_page_config(page_title="Palindrome Checker", page_icon="🔁", layout="centered")
    st.title("Palindrome Checker")
    st.write("Enter text below and the app will tell you whether it's a palindrome.")

    with st.form(key="palindrome_form"):
        sample_examples = {
            "A man, a plan, a canal: Panama": "A man, a plan, a canal: Panama",
            "No lemon, no melon": "No lemon, no melon",
            "racecar": "racecar",
            "Hello, world!": "Hello, world!",
            "": "",
        }

        example = st.selectbox(
            "Examples",
            options=list(sample_examples.keys()),
            format_func=lambda k: k if k != "" else "<empty>",
            index=0,
        )

        text_input = st.text_area("Text to check", value=sample_examples[example], height=120, placeholder="Type or paste text here...")

        col1, col2, col3 = st.columns(3)
        with col1:
            ignore_case = st.checkbox("Ignore case", value=True, help="Treat uppercase and lowercase letters as the same.")
        with col2:
            ignore_spaces = st.checkbox("Ignore spaces", value=True, help="Ignore whitespace when checking for palindrome.")
        with col3:
            ignore_punctuation = st.checkbox("Ignore punctuation", value=True, help="Ignore punctuation and symbols.")

        submitted = st.form_submit_button("Check")

    if submitted:
        if text_input is None or text_input.strip() == "":
            st.warning("Please enter some text to check.")
            return

        is_pal, normalized, reversed_norm = evaluate_palindrome(
            text_input,
            ignore_case=ignore_case,
            ignore_spaces=ignore_spaces,
            ignore_punctuation=ignore_punctuation,
        )

        if is_pal:
            st.success("This is a palindrome ✅")
        else:
            st.error("This is not a palindrome ❌")

        st.write("Normalization settings:")
        st.write(f"- Ignore case: {'Yes' if ignore_case else 'No'}")
        st.write(f"- Ignore spaces: {'Yes' if ignore_spaces else 'No'}")
        st.write(f"- Ignore punctuation: {'Yes' if ignore_punctuation else 'No'}")

        st.write("Normalized values (used for comparison):")
        st.code(f"Normalized: {normalized}\nReversed:   {reversed_norm}")

        if not is_pal:
            # Provide a helpful hint: show which characters differ (simple approach)
            if normalized and reversed_norm:
                # Find first differing position
                diff_index = next((i for i, (a, b) in enumerate(zip(normalized, reversed_norm)) if a != b), None)
                if diff_index is not None:
                    st.write(f"First difference at position {diff_index + 1} of the normalized string (1-based).")

    st.markdown("---")
    st.write("About")
    st.write("This simple app checks whether an input string is a palindrome. You can toggle how the text is normalized before comparison (case, spaces, punctuation).")

if __name__ == "__main__":
    main()