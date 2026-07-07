# from fastapi import FastAPI

# from graph.workflow import build_graph

# app = FastAPI()

# graph = build_graph()


# @app.post("/generate")
# def generate(request: dict):

#     result = graph.invoke(
#         {
#             "user_request": request["prompt"]
#         }
#     )

#     return result