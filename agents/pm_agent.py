from builder_tools.llm import get_llm
import json
import re


def pm_agent(state):

    llm = get_llm()

    prompt = f"""
    You are a product manager.

    User request:
    {state["user_request"]}

    Return ONLY valid JSON.

    Format:

    {{
        "app_name": "", 
        "description": "",
        "language": "",
        "features": []
    }}

    - "app_name" should be a concise name without spaces or special characters.
    - Do not add any features that were not explicitly requested.
    """

    response = llm.invoke(prompt)

    content = response.content

    content = content.replace("```json", "")
    content = content.replace("```", "")
    content = content.strip()

    print("\n" + "=" * 80)
    print("PM AGENT OUTPUT")
    print("=" * 80)
    print(content)
    print("=" * 80)

    return {
        "requirements": content,
        "retry_count": 0,
        "debug_info": None,
        "fixed_files": {},
    }