import os
import signal
import subprocess
import time
from pathlib import Path
from typing import Any, Dict

STREAMLIT_PORT = 8501


def execution_agent(state: Dict[str, Any]) -> Dict[str, Any]:

    project_path = Path(state["project_path"])

    print("\n" + "=" * 80)
    print("EXECUTION AGENT")
    print("=" * 80)

    # -------------------------------------------------------
    # Kill previous Streamlit process
    # -------------------------------------------------------

    previous_pid = state.get("streamlit_pid")

    if previous_pid:

        try:

            print(f"Stopping previous Streamlit process ({previous_pid})")

            os.kill(previous_pid, signal.SIGTERM)

            time.sleep(2)

        except Exception:

            pass

    # -------------------------------------------------------
    # Create new log file
    # -------------------------------------------------------

    log_file = project_path / "streamlit.log"

    log = open(
        log_file,
        "w",
        encoding="utf-8",
    )

    # -------------------------------------------------------
    # Launch Streamlit
    # -------------------------------------------------------

    process = subprocess.Popen(
        [
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(STREAMLIT_PORT),
        ],
        cwd=project_path,
        stdout=log,
        stderr=log,
        text=True,
    )

    time.sleep(5)

    log.flush()

    print(f"Execution completed.")
    print(f"PID : {process.pid}")
    print(f"Logs : {log_file}")

    return {

        "execution_status": "completed",

        "execution_output": f"http://localhost:{STREAMLIT_PORT}",

        "log_file": str(log_file),

        "streamlit_pid": process.pid,
    }