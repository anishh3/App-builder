from pathlib import Path


def file_writer_agent(state):

    architecture = state["architecture"]

    project_name = architecture["project_name"]

    project_dir = Path(
        f"generated_projects/{project_name}"
    )

    project_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    for file_name in architecture["files"]:

        file_path = project_dir / file_name

        file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        file_path.touch(
            exist_ok=True
        )

    print("\n" + "="*80)
    print("PROJECT CREATED")
    print("="*80)
    print(project_dir.resolve())

    return {
        "project_path": str(project_dir)
    }