from pathlib import Path

from builder_tools.llm import get_llm


def developer_agent(state):

    llm = get_llm()

    requirements = state["requirements"]
    architecture = state["architecture"]
    project_path = Path(state["project_path"])

    generated_files = state.get("generated_files", {})
    log_analysis = state.get("log_analysis", {})
    retry_count = state.get("retry_count", 0)

    print("\n" + "=" * 80)
    print("DEVELOPER AGENT")
    print("=" * 80)

    # -------------------------------------------------------
    # First Generation
    # -------------------------------------------------------

    if not log_analysis:

        files_to_generate = []

        for file_name in architecture["files"]:

            files_to_generate.append(
                {
                    "path": file_name,
                    "reason": "",
                    "instructions": "",
                }
            )

    # -------------------------------------------------------
    # Debug Iteration
    # -------------------------------------------------------

    else:

        files_to_generate = log_analysis["files"]

        retry_count += 1

    for file_info in files_to_generate:

        file_name = Path(file_info["path"]).name

        reason = file_info["reason"]

        instructions = file_info["instructions"]

        file_path = project_path / file_name

        existing_code = ""

        if file_path.exists():

            existing_code = file_path.read_text(
                encoding="utf-8"
            )

        if log_analysis:

            prompt = f"""
You are a senior software engineer.

The project has already been generated.

Your task is to modify ONLY ONE file.

Requirements:

{requirements}

Architecture:

{architecture}

Current File:

{file_name}

Reason:

{reason}

Instructions:

{instructions}

Current Code:

{existing_code}

Rules:

1. Modify ONLY this file.

2. Fix ONLY the reported issue.

3. Preserve all existing functionality.

4. Return the COMPLETE updated file.

5. No markdown.

6. No explanations.
"""

        else:

            prompt = f"""
You are a senior software engineer.

Requirements:

{requirements}

Architecture:

{architecture}

Generate ONLY the contents of

{file_name}

Rules:

1. Production-ready code.

2. Return ONLY file contents.

3. No markdown.

4. No explanations.
"""

        response = llm.invoke(prompt)

        content = (
            response.content
            .replace("```python", "")
            .replace("```", "")
            .strip()
        )

        file_path.write_text(
            content,
            encoding="utf-8",
        )

        generated_files[file_name] = content

        print("\n" + "=" * 80)
        print(f"UPDATED : {file_name}")
        print("=" * 80)
        print(content[:500])

    return {
        "generated_files": generated_files,
        "retry_count": retry_count,
    }