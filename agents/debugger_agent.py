from pathlib import Path

from builder_tools.llm import get_llm


def debugger_agent(state):

    llm = get_llm()

    project_path = state["project_path"]
    error = state["error"]

    files_context = ""

    for file_path in Path(project_path).rglob("*"):

        if file_path.is_file():

            try:

                content = file_path.read_text(
                    encoding="utf-8"
                )

                files_context += f"""

FILE: {file_path.relative_to(project_path)}

{content}

"""

            except:
                pass

    prompt = f"""
You are a senior software debugging engineer.

Application Error:

{error}

Project Files:

{files_context}

Task:

1. Identify the root cause.
2. Fix the code.
3. Return ONLY valid JSON.

Format:

{{
    "app.py": "fixed code",
    "core.py": "fixed code"
}}

Rules:

- Return ONLY files that need modification.
- Do not explain.
- Do not use markdown.
- Return valid JSON only.
"""

    response = llm.invoke(prompt)

    print("\n" + "=" * 80)
    print("DEBUGGER OUTPUT")
    print("=" * 80)
    print(response.content)
    print("=" * 80)

    return {
        "fixed_files": response.content
    }