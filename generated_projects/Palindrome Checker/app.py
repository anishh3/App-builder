import importlib
import logging
import re
from typing import Callable, Optional

import streamlit as st

from palindrome_checker import core

LOGGER = logging.getLogger("palindrome_checker.app")
logging.basicConfig(level=logging.INFO)


def _normalize_text(
    text: str, ignore_case: bool, ignore_spaces: bool, ignore_punctuation: bool
) -> str:
    if ignore_spaces:
        text = "".join(text.split())
    if ignore_punctuation:
        # Remove anything that's not a letter or number (ASCII). This is simple and predictable.
        text = re.sub(r"[^A-Za-z0-9]+", "", text)
    if ignore_case:
        # casefold is recommended for caseless matching
        text = text.casefold()
    return text


def _call_core_is_palindrome(
    text: str,
    normalized: str,
    ignore_case: bool,
    ignore_spaces: bool,
    ignore_punctuation: bool,
) -> Optional[bool]:
    """
    Try to use palindrome_checker.core.is_palindrome if available.
    Supports several possible function signatures:
    - is_palindrome(text)
    - is_palindrome(text, ignore_case=..., ignore_spaces=..., ignore_punctuation=...)
    If not compatible, return None so caller can fall back to a local check.
    """
    is_palindrome = getattr(core, "is_palindrome", None)
    if not callable(is_palindrome):
        return None

    try:
        # Try preferred signature with options
        return is_palindrome(
            text,
            ignore_case=ignore_case,
            ignore_spaces=ignore_spaces,
            ignore_punctuation=ignore_punctuation,
        )
    except TypeError:
        # Fallback to single-argument signature
        try:
            return is_palindrome(text)
        except Exception:
            LOGGER.exception("core.is_palindrome raised an unexpected exception")
            return None
    except Exception:
        LOGGER.exception("core.is_palindrome raised an unexpected exception")
        return None


def _local_is_palindrome(normalized: str) -> bool:
    return normalized == normalized[::-1]


def _render_fallback_ui():
    st.title("Palindrome Checker")
    st.write("Enter text below to check whether it is a palindrome.")

    with st.form(key="palindrome_form"):
        user_input = st.text_area("Input text", "", max_chars=10_000)
        col1, col2, col3 = st.columns(3)
        with col1:
            ignore_case = st.checkbox("Ignore case", value=True)
        with col2:
            ignore_spaces = st.checkbox("Ignore spaces", value=True)
        with col3:
            ignore_punctuation = st.checkbox("Ignore punctuation", value=True)

        submitted = st.form_submit_button("Check")

    if not submitted:
        return

    normalized = _normalize_text(
        user_input, ignore_case, ignore_spaces, ignore_punctuation
    )

    # Prefer using the core implementation if available
    try:
        result = _call_core_is_palindrome(
            user_input, normalized, ignore_case, ignore_spaces, ignore_punctuation
        )
    except Exception:
        LOGGER.exception("Error calling core.is_palindrome")
        result = None

    if result is None:
        # Fall back to local check using the normalized string
        result = _local_is_palindrome(normalized)

    if user_input.strip() == "":
        st.info("Please enter some text to check.")
        return

    st.markdown("### Result")
    if result:
        st.success("✅ This is a palindrome.")
    else:
        st.error("❌ This is not a palindrome.")

    with st.expander("Details"):
        st.write("Original input:")
        st.code(user_input)
        st.write("Normalized input:")
        st.code(normalized)
        st.write("Used options:")
        st.write(
            {
                "ignore_case": ignore_case,
                "ignore_spaces": ignore_spaces,
                "ignore_punctuation": ignore_punctuation,
            }
        )


def main():
    # Configure the Streamlit page
    st.set_page_config(page_title="Palindrome Checker", page_icon="🔁", layout="centered")
    # First, try to delegate rendering to palindrome_checker.ui if it exposes a renderer.
    try:
        ui_module = importlib.import_module("palindrome_checker.ui")
    except Exception:
        ui_module = None
        LOGGER.info("palindrome_checker.ui not available; using fallback UI")

    render_fn: Optional[Callable] = None
    if ui_module is not None:
        # Common function names to try
        for name in ("run", "main", "render", "render_app", "app"):
            candidate = getattr(ui_module, name, None)
            if callable(candidate):
                render_fn = candidate
                LOGGER.info("Using UI renderer: palindrome_checker.ui.%s", name)
                break

    if render_fn is not None:
        try:
            # Attempt to call the UI renderer. Prefer calling it with no args.
            render_fn()
            return
        except TypeError:
            # If renderer expects dependencies, try to provide the core.is_palindrome callable.
            try:
                render_fn(core.is_palindrome)
                return
            except Exception:
                LOGGER.exception("UI renderer raised an exception; falling back to built-in UI")
        except Exception:
            LOGGER.exception("UI renderer raised an exception; falling back to built-in UI")

    # Fallback to a simple built-in UI if no renderer found or it failed.
    try:
        _render_fallback_ui()
    except Exception:
        LOGGER.exception("Unhandled exception in fallback UI")
        st.error("An unexpected error occurred while rendering the application.")


if __name__ == "__main__":
    main()