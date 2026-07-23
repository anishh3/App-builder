import uuid

from graph.workflow import build_graph

graph = build_graph()


def generate_project(user_request: str, task=None):

    thread_id = str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    progress_map = {
        "pm": 20,
        "architect": 40,
        "writer": 60,
        "developer": 80,
        "execution": 100,
    }

    for event in graph.stream(
        {
            "user_request": user_request
        },
        config=config
    ):

        print("=" * 80)
        print(event)

        node = next(iter(event))

        print(f"Completed : {node}")

        if task:
            task.update_state(
                state="PROGRESS",
                meta={
                    "current_agent": node,
                    "progress": progress_map[node]
                }
            )

    # Retrieve the latest checkpointed state
    snapshot = graph.get_state(config)

    print("=" * 80)
    print("FINAL STATE")
    print("=" * 80)
    print(snapshot.values)

    return snapshot.values