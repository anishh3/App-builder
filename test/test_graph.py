# from services.project_service import generate_project

# result = generate_project("Build a mock weather checker application using streamlit , which will give random number for weather of a city , dont include any api calls or any other external dependencies , just give random number for weather of a city")
from graph.workflow import build_graph

graph = build_graph()

thread_id = "debug2"

graph.invoke(
    {
        "user_request": "Build a mock weather checker application using streamlit , which will give random number for weather of a city , dont include any api calls or any other external dependencies , just give random number for weather of a city"
    },
    config={
        "configurable": {
            "thread_id": thread_id
        }
    }
)


# graph.invoke(
#     None,
#     config={
#         "configurable": {
#             "thread_id": thread_id
#         }
#     }
# )


