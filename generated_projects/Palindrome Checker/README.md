Palindrome Checker

Project
A simple Streamlit-based Python application that checks whether an input string is a palindrome. The app provides a minimal user interface to enter text and displays whether the normalized form of the input reads the same forwards and backwards.

Key features
- Determines whether an input string is a palindrome.
- Streamlit-based UI for entering input and displaying results.
- Core logic is isolated in a small, testable module.
- Unit tests included.

Behavior and normalization
The palindrome check performs normalization before comparison:
- Text is lowercased.
- Non-alphanumeric characters (including whitespace and punctuation) are ignored.
This means inputs like "A man, a plan, a canal: Panama" will be treated as palindromes.

Quickstart (local)
1. Create and activate a virtual environment (recommended)
   python -m venv .venv
   On macOS/Linux:
     source .venv/bin/activate
   On Windows (PowerShell):
     .venv\Scripts\Activate.ps1

2. Install dependencies
   pip install -r requirements.txt

3. Run the Streamlit app
   streamlit run app.py

4. Open your browser to the URL printed by Streamlit (usually http://localhost:8501)

Alternative: Using Poetry
If you prefer Poetry and the included pyproject.toml:
   poetry install
   poetry run streamlit run app.py

Running tests
Unit tests are located in the tests/ directory and use pytest.
To run tests:
   pip install -r requirements.txt
   pytest -q

Project layout
- app.py: Streamlit application entrypoint.
- palindrome_checker/
  - __init__.py
  - core.py       : Core palindrome logic (api: is_palindrome(text: str) -> bool).
  - ui.py         : UI helper functions for Streamlit (keeps app.py concise).
- tests/
  - test_core.py  : Unit tests for the core palindrome logic.
- .streamlit/config.toml: Streamlit configuration.
- requirements.txt: Pinning runtime dependencies.
- pyproject.toml: Project metadata and (optional) Poetry configuration.
- LICENSE: Project license.
- .gitignore: Recommended ignores.

Usage examples
- Input: "Racecar" -> Result: Palindrome
- Input: "Hello, world!" -> Result: Not a palindrome
- Input: "A man, a plan, a canal: Panama" -> Result: Palindrome

Testing guidance
- Tests focus on the normalization and correctness of the core logic.
- Add tests to tests/test_core.py when extending normalization rules or handling new edge cases.

Deployment
- The app can be deployed to Streamlit Community Cloud, Heroku, or any platform supporting Python web apps.
- Ensure the requirements.txt is available to the target environment.
- For Streamlit Community Cloud, create a new app and point it at this repository. The default command is:
   streamlit run app.py

Contributing
- Fork the repository and create a feature branch.
- Make small, test-covered changes where applicable.
- Run the test suite before submitting a pull request.
- Follow the existing code style and keep the core logic in palindrome_checker/core.py for testability.

License
See the LICENSE file for license terms.

Contact
For questions or issues, open an issue in the repository.