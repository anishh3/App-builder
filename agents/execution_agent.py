import asyncio
import json
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict

import websockets

PORT_RANGE_START = 8501
PORT_RANGE_END = 8600

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]
BROWSER_SESSION_WAIT_SECONDS = 8


def _find_free_port(start: int = PORT_RANGE_START, end: int = PORT_RANGE_END) -> int:
    for port in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No free port available in range {start}-{end}")


def _find_chrome() -> str | None:
    found = shutil.which("chrome") or shutil.which("chrome.exe")
    if found:
        return found
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def _drive_browser_session(port: int, wait_seconds: int = BROWSER_SESSION_WAIT_SECONDS) -> None:
    """Streamlit does not execute app.py's script body until a real client
    session connects over its WebSocket -- a bare TCP/HTTP check is not
    enough. Load the app with a real headless-Chrome session so the server
    actually runs the generated code and any failure lands in streamlit.log."""

    chrome_path = _find_chrome()

    if not chrome_path:
        print("Chrome not found -- skipping browser-driven execution, log may stay empty on failure.")
        return

    user_data_dir = Path(tempfile.mkdtemp(prefix="builder_execution_chrome_"))
    devtools_port_file = user_data_dir / "DevToolsActivePort"

    chrome = subprocess.Popen(
        [
            chrome_path,
            "--remote-debugging-port=0",
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-data-dir={user_data_dir}",
            "about:blank",
        ]
    )

    try:

        for _ in range(20):
            if devtools_port_file.exists() and devtools_port_file.stat().st_size > 0:
                break
            time.sleep(0.5)
        else:
            print("Chrome DevToolsActivePort file never appeared -- skipping browser-driven execution.")
            return

        cdp_port = int(devtools_port_file.read_text().splitlines()[0])
        targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{cdp_port}/json").read())
        ws_url = targets[0]["webSocketDebuggerUrl"]

        async def _drive():
            async with websockets.connect(ws_url, max_size=None) as ws:

                async def send(method, params=None, id_=1):
                    await ws.send(json.dumps({"id": id_, "method": method, "params": params or {}}))
                    while True:
                        resp = json.loads(await ws.recv())
                        if resp.get("id") == id_:
                            return resp

                await send("Page.enable", id_=1)
                await send("Page.navigate", {"url": f"http://localhost:{port}/"}, id_=2)
                await asyncio.sleep(wait_seconds)

        asyncio.run(_drive())

    except Exception as e:

        print(f"Browser-driven execution failed ({e!r}) -- log may stay empty on failure.")

    finally:

        try:
            chrome.terminate()
            chrome.wait(timeout=5)
        except Exception:
            try:
                chrome.kill()
            except Exception:
                pass

        shutil.rmtree(user_data_dir, ignore_errors=True)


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

    port = _find_free_port()

    process = subprocess.Popen(
        [
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(port),
        ],
        cwd=project_path,
        stdout=log,
        stderr=log,
        text=True,
    )

    time.sleep(2)

    print(f"Driving a browser session against http://localhost:{port}/ so Streamlit actually runs app.py...")

    _drive_browser_session(port)

    log.flush()

    print(f"Execution completed.")
    print(f"PID : {process.pid}")
    print(f"Port : {port}")
    print(f"Logs : {log_file}")

    return {

        "execution_status": "completed",

        "execution_output": f"http://localhost:{port}",

        "log_file": str(log_file),

        "streamlit_pid": process.pid,
    }