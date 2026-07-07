from services.tasks import generate_project_task

task = generate_project_task.delay(
    "Build a palindrome checker application using streamlit"
)

print(task.id)