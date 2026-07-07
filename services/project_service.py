from graph.workflow import build_graph

graph = build_graph()


def generate_project(user_request: str):

    import uuid

    thread_id = str(uuid.uuid4())

    result = graph.invoke(
        {
            "user_request": user_request
        },
        config={
            "configurable": {
                "thread_id": thread_id
            }
        }
    )

    return {
    "project_path": result["project_path"],
    "execution_status": result["execution_status"]
}