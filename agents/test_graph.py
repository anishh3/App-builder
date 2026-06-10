# test_graph.py

from graph.workflow import build_graph

graph = build_graph()

result = graph.invoke({
    "user_request": "Build a palindrome checker in Python and use streamlit for the UI"
})

# print(result)