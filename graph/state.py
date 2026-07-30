from typing import Optional, TypedDict


class BuilderState(TypedDict):
    # ========= User Input =========
    user_request: str

    # ========= PM Agent =========
    requirements: dict

    # ========= Architect Agent =========
    architecture: dict

    # ========= Writer / Developer =========
    project_path: str
    generated_files: dict
    fixed_files: dict

    # ========= Execution =========
    execution_result: dict

    # ========= Debugger =========
    retry_count: int
    debug_info: Optional[dict]