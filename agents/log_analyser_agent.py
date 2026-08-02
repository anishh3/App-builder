import json
from pathlib import Path

from builder_tools.llm import get_llm


def log_analyzer_agent(state):

    llm = get_llm()

    log_file = Path(state["log_file"])

    logs = log_file.read_text(
        encoding="utf-8",
        errors="ignore",
    )

    prompt = f"""
You are an expert software debugging engineer.

Analyze the execution logs below.

Determine:

1. Whether execution succeeded.
2. Root cause of failure.
3. Exception type.
4. Which project files require modification.
5. For each file, explain what must be fixed.

IMPORTANT:

Return PROJECT RELATIVE file paths ONLY.

Examples:

app.py
src/main.py
src/utils/helpers.py
tests/test_app.py

NEVER return:

C:\\Users\\...
/home/user/...
D:\\Projects\\...

Return ONLY valid JSON.

Format:

{{
    "status": "success" | "failed",

    "root_cause": "",

    "error_type": "",

    "files": [
        {{
            "path": "",
            "reason": "",
            "instructions": ""
        }}
    ]
}}

If execution succeeded return

{{
    "status":"success",
    "root_cause":"",
    "error_type":"",
    "files":[]
}}

Execution Logs:

{logs}
"""

    response = llm.invoke(prompt)

    content = (
        response.content
        .replace("```json", "")
        .replace("```", "")
        .strip()
    )

    try:

        analysis = json.loads(content)

    except Exception:

        analysis = {
            "status": "failed",
            "root_cause": "Failed to parse Log Analyzer response.",
            "error_type": "JSONParseError",
            "files": [],
        }

    print("\n" + "=" * 80)
    print("LOG ANALYZER")
    print("=" * 80)
    print(json.dumps(analysis, indent=4))
    print("=" * 80)

    return {
        "log_analysis": analysis
    }