from graph.workflow import build_graph

graph = build_graph()

# Run workflow
graph.invoke(
    {
        "user_request": "Build a streamlit palindrome checker"
    },
    config={
        "configurable": {
            "thread_id": "project_1"
        }
    }
)

# Read saved state
state = graph.get_state(
    {
        "configurable": {
            "thread_id": "project_1"
        }
    }
)

print("\nSTATE VALUES")
print("=" * 80)
print(state.values)