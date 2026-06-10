"""
Palindrome Checker package.

Provides core palindrome checking logic and a Streamlit UI entrypoint.
"""

__all__ = ["is_palindrome", "run_app", "__version__"]

__version__ = "0.1.0"
__author__ = "Palindrome Checker contributors"

from .core import is_palindrome  # noqa: F401
from .ui import run_app  # noqa: F401