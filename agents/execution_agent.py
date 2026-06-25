import subprocess
from typing import Any, Dict


def execution_agent(state: Dict[str, Any]) -> Dict[str, str]:

    project_path = state["project_path"]

    print("\n" + "=" * 80)
    print("EXECUTION AGENT")
    print("=" * 80)

    process = subprocess.Popen(
        ["streamlit", "run", "app.py"],
        cwd=project_path,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        stdout, stderr = process.communicate(timeout=10)

    except subprocess.TimeoutExpired:

        print("Application is still running after 10 seconds.")

        process.terminate()

        try:
            stdout, stderr = process.communicate(timeout=5)

        except subprocess.TimeoutExpired:

            process.kill()

            stdout, stderr = process.communicate()

    stdout = stdout or ""
    stderr = stderr or ""

    print("\nSTDOUT")
    print("=" * 80)
    print(stdout)

    print("\nSTDERR")
    print("=" * 80)
    print(stderr)

    error_detected = any(
        keyword in stderr
        for keyword in [
            "Traceback",
            "Exception",
            "Error",
            "ModuleNotFoundError",
            "ImportError",
            "TypeError",
            "ValueError",
            "AttributeError",
            "StreamlitAPIException",
        ]
    )

    return {
        "execution_status": (
            "failed"
            if error_detected
            else "success"
        ),
        "execution_output": stdout,
        "error_logs": stderr,
    }