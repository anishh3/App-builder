from typing import TypedDict
class BuilderState(TypedDict):

    user_request: str

    requirements: dict
    architecture: dict

    project_path: str
    generated_files: dict
    fixed_files: dict

    execution_status: str
    execution_output: str
    log_file: str

    log_analysis: dict

    retry_count: int

    streamlit_pid: int | None