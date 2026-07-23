import subprocess
import time
import requests
from typing import Any, Dict

STREAMLIT_PORT = 8501
STARTUP_TIMEOUT = 30  # seconds


def execution_agent(state: Dict[str, Any]) -> Dict[str, Any]:

    project_path = state["project_path"]

    print("\n" + "=" * 80)
    print("EXECUTION AGENT")
    print("=" * 80)

    process = subprocess.Popen(
        [
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(STREAMLIT_PORT),
        ],
        cwd=project_path,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    start = time.time()

    while time.time() - start < STARTUP_TIMEOUT:

        # Did the process crash?
        if process.poll() is not None:

            stderr = process.stderr.read() if process.stderr else ""
            stdout = process.stdout.read() if process.stdout else ""

            print("\nAPPLICATION CRASHED")
            print("=" * 80)
            print(stderr)

            return {
                "execution_status": "failed",
                "execution_output": stdout,
                "error_logs": stderr,
            }

        # Is Streamlit accepting connections?
        try:

            response = requests.get(
                f"http://localhost:{STREAMLIT_PORT}",
                timeout=2,
            )

            if response.status_code < 500:

                print("\nAPPLICATION STARTED SUCCESSFULLY")
                print("=" * 80)
                print(
                    f"URL : http://localhost:{STREAMLIT_PORT}"
                )

                return {
                    "execution_status": "success",
                    "execution_output": f"http://localhost:{STREAMLIT_PORT}",
                    "error_logs": "",
                }

        except requests.exceptions.RequestException:
            pass

        time.sleep(1)

    print("\nAPPLICATION FAILED TO START")
    print("=" * 80)

    process.terminate()

    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()

    stderr = process.stderr.read() if process.stderr else ""
    stdout = process.stdout.read() if process.stdout else ""

    return {
        "execution_status": "failed",
        "execution_output": stdout,
        "error_logs": f"Application failed to start within {STARTUP_TIMEOUT} seconds.\n\n{stderr}",
    }