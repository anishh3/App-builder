from builder_tools.llm import get_llm
import json


def architect_agent(state):

    llm = get_llm()

    prompt = f"""
You are a senior software architect.

Requirements:

{state["requirements"]}

Your job is ONLY to design the project structure.

Return ONLY valid JSON.

Format:

{{
    "project_name": "",
    "project_type": "",
    "folders": [],
    "files": []
}}

Rules:

1. DO NOT generate source code.
2. DO NOT generate file contents.
3. DO NOT generate implementation details.
4. ONLY decide the project structure.
5. Keep the architecture minimal.
6. Use the language specified in the requirements.
7. Include all folders required for the project.
8. Include all files required for the project.
9. Return valid JSON only.
10. No markdown.
11. No explanations.

Example Output:

{{
    "project_name": "PalindromeChecker",
    "project_type": "streamlit_app",
    "folders": [],
    "files": [
        "app.py",
        "requirements.txt",
        "README.md"
    ]
}}

Output:
"""

    response = llm.invoke(prompt)

    content = response.content

    content = content.replace("```json", "")
    content = content.replace("```", "")
    content = content.strip()

    print("\n" + "=" * 80)
    print("ARCHITECT OUTPUT")
    print("=" * 80)
    print(content)
    print("=" * 80)

    architecture = json.loads(content)

    print(type(architecture))

    return {
        "architecture": architecture
    }