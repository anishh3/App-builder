import subprocess
import time
from typing import Any, Dict

import requests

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

        # Process crashed
        if process.poll() is not None:

            stdout = process.stdout.read() if process.stdout else ""
            stderr = process.stderr.read() if process.stderr else ""

            print("\nAPPLICATION CRASHED")
            print("=" * 80)
            print(stderr)

            return {
                "execution_result": {
                    "status": "failed",
                    "stdout": stdout,
                    "stderr": stderr,
                    "app_url": None,
                    "exit_code": process.returncode,
                }
            }

        # Check whether Streamlit is running
        try:

            response = requests.get(
                f"http://localhost:{STREAMLIT_PORT}",
                timeout=2,
            )

            if response.status_code < 500:

                print("\nAPPLICATION STARTED SUCCESSFULLY")
                print("=" * 80)
                print(f"URL : http://localhost:{STREAMLIT_PORT}")

                return {
                    "execution_result": {
                        "status": "success",
                        "stdout": "",
                        "stderr": "",
                        "app_url": f"http://localhost:{STREAMLIT_PORT}",
                        "exit_code": 0,
                    }
                }
                # return {
                #     "execution_result": {
                #         "status": "failed",
                #         "stdout": "",
                #         "stderr": "Forced debugger test",
                #         "app_url": None,
                #         "exit_code": 1,
                #     }
                # }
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

    stdout = process.stdout.read() if process.stdout else ""
    stderr = process.stderr.read() if process.stderr else ""

    return {
        "execution_result": {
            "status": "failed",
            "stdout": stdout,
            "stderr": (
                f"Application failed to start within "
                f"{STARTUP_TIMEOUT} seconds.\n\n{stderr}"
            ),
            "app_url": None,
            "exit_code": -1,
        }
    }

