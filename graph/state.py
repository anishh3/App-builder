from typing import TypedDict

class BuilderState(TypedDict):

    user_request: str

    requirements: dict

    architecture: dict

    project_path: str

    generated_files: dict
