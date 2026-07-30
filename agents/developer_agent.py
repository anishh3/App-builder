from pathlib import Path

from builder_tools.llm import get_llm


def developer_agent(state):

    llm = get_llm()

    requirements = state["requirements"]
    architecture = state["architecture"]
    project_path = state["project_path"]
    generated_files = {}
    for file_name in architecture["files"]:

        prompt = f"""
        You are a senior software engineer.

        Requirements:
        {requirements}

        Architecture:
        {architecture}

        Generate ONLY the contents of:

        {file_name}

        Rules:
        1. Return only file contents.
        2. No markdown.
        3. No explanations.
        4. Generate production-ready code.
        """

        response = llm.invoke(prompt)

        content = response.content.strip()

        file_path = Path(project_path) / file_name

        file_path.write_text(
            content,
            encoding="utf-8"
        )

        print("\n" + "=" * 80)
        print(f"GENERATED: {file_name}")
        print("=" * 80)
        print(content[:500])

    return {
        "status": "completed",
        "generated_files": generated_files
    }