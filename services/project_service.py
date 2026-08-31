import uuid

from graph.workflow import build_graph

MAX_RETRIES = 3

graph = build_graph()


def generate_project(user_request: str, task=None):

    thread_id = str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    for event in graph.stream(
        {
            "user_request": user_request
        },
        config=config,
    ):

        print("\n" + "=" * 80)
        print(event)

        node = next(iter(event))

        snapshot = graph.get_state(config)

        retry_count = snapshot.values.get("retry_count", 0)

        if retry_count == 0:
            phase = "project_generation"
        else:
            phase = "debug_retry"

        print(f"Completed : {node}")

        if task:

            task.update_state(
                state="PROGRESS",
                meta={
                    "phase": phase,
                    "current_agent": node,
                    "retry": retry_count,
                    "max_retries": MAX_RETRIES,
                },
            )

    snapshot = graph.get_state(config)

    print("\n" + "=" * 80)
    print("FINAL STATE")
    print("=" * 80)
    print(snapshot.values)

    if task:

        task.update_state(
            state="SUCCESS",
            meta={
                "phase": "completed",
                "current_agent": "completed",
                "retry": snapshot.values.get("retry_count", 0),
                "max_retries": MAX_RETRIES,
            },
        )

    return snapshot.values