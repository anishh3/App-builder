"""
Manual verification harness for the debugger agent (agents/log_analyser_agent.py).

Not a pytest suite -- run with agent-builder's Scripts dir prepended to PATH
so the bare `streamlit` command execution_agent shells out to resolves, but
WITHOUT `conda activate agent-builder` -- that env's openssl activation hook
sets SSL_CERT_FILE to a cacert.pem that does not exist on this machine, which
breaks every Azure OpenAI (get_llm) call. Invoking the interpreter by
absolute path with PATH extended manually avoids sourcing that hook:

    PATH="/c/Users/<you>/anaconda3/envs/agent-builder/Scripts:$PATH" \\
        "/c/Users/<you>/anaconda3/envs/agent-builder/python.exe" test/test_debugger_agent.py

Critically, this also drives a real headless-Chrome page load (via raw CDP)
against the launched Streamlit app after each execution_agent call. Streamlit
does not execute app.py's script body at process startup -- it only runs the
script once a real client session connects over its `_stcore/stream`
WebSocket, which requires the full browser/JS handshake (a plain HTTP GET or
a bare WebSocket connect is NOT enough, confirmed empirically). Without this
step, streamlit.log never contains a traceback regardless of how long you
wait, and log_analyzer_agent would always see a "clean" log.

It copies the existing MockWeatherChecker sample project, injects a
guaranteed top-level exception, and calls execution_agent -> log_analyzer_agent
-> route_after_execution -> developer_agent directly (bypassing Celery/FastAPI/
the LangGraph graph) to exercise the full failure-detect -> patch -> success-
detect loop against real subprocess/log behavior.
"""

import asyncio
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import websockets  # noqa: E402
from langgraph.graph import END  # noqa: E402

import agents.log_analyser_agent as laa  # noqa: E402
from agents.execution_agent import execution_agent  # noqa: E402
from agents.developer_agent import developer_agent  # noqa: E402
from builder_tools.functions import route_after_execution  # noqa: E402

SAMPLE_PROJECT = REPO_ROOT / "generated_projects" / "MockWeatherChecker"
INJECTED_MARKER = "INJECTED_TEST_FAILURE"
ANCHOR_LINE = "from typing import Dict, Any"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

results = []  # list[tuple[str, bool, str]]
fragilities = {
    "0_no_script_execution_without_browser_session": (
        "CONFIRMED (see harness docstring): Streamlit never runs app.py's script body "
        "until a real client session connects over its WebSocket -- a plain HTTP GET or "
        "raw WebSocket connect is not enough. execution_agent never drives a browser, "
        "so in production streamlit.log will almost never contain a script-execution "
        "traceback regardless of how long it waits."
    ),
    "1_silent_json_parse_fallback": "NOT triggered",
    "2_five_second_sleep_sufficiency": "not measured",
    "3_subdirectory_flattening": "not applicable (flat file list)",
    "4_keyerror_on_missing_fields": "NOT triggered",
}


def drive_browser_session(port: int, wait_seconds: int = 8) -> bool:
    """Load the Streamlit app with a real headless-Chrome session so its
    WebSocket handshake completes and the server actually executes app.py.
    Returns True if a CDP connection was established. Only ever kills the
    single Chrome process it launches itself (tracked by exact PID) --
    never touches unrelated Chrome instances."""
    import tempfile

    user_data_dir = Path(tempfile.mkdtemp(prefix="debugger_agent_test_chrome_"))
    devtools_port_file = user_data_dir / "DevToolsActivePort"

    chrome = subprocess.Popen(
        [
            CHROME_PATH,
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
            print("WARNING: Chrome DevToolsActivePort file never appeared")
            return False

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
        return True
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


def record(stage, passed, detail=""):
    results.append((stage, passed, detail))
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {stage}" + (f" -- {detail}" if detail else ""))


def install_json_diagnostic():
    orig_loads = laa.json.loads

    def debug_loads(s, *a, **kw):
        try:
            return orig_loads(s, *a, **kw)
        except Exception:
            print("\n----- RAW LOG-ANALYZER LLM RESPONSE (JSON parse failed) -----")
            print(s)
            print("----- END RAW RESPONSE -----\n")
            fragilities["1_silent_json_parse_fallback"] = "TRIGGERED (see raw response above)"
            raise

    laa.json.loads = debug_loads


def wait_for_marker(log_path: Path, marker: str, extra_seconds: int = 5):
    """execution_agent already slept 5s before returning; poll a bit more and
    report how long it actually took for the marker to show up."""
    start = time.time()
    if marker in log_path.read_text(encoding="utf-8", errors="ignore"):
        return 0.0
    for _ in range(extra_seconds):
        time.sleep(1)
        if marker in log_path.read_text(encoding="utf-8", errors="ignore"):
            return time.time() - start
    return None  # never showed up


def kill_pid(pid):
    if not pid:
        return
    try:
        os.kill(pid, signal.SIGTERM)
        time.sleep(1)
    except Exception:
        pass


def main():
    if shutil.which("streamlit") is None:
        print(
            "ERROR: 'streamlit' is not resolvable on PATH. Prepend the agent-builder "
            "env's Scripts dir to PATH (do NOT `conda activate` it -- see module "
            "docstring for why that breaks Azure OpenAI SSL calls)."
        )
        sys.exit(1)

    if not Path(CHROME_PATH).exists():
        print(f"ERROR: Chrome not found at {CHROME_PATH} -- needed to drive a real Streamlit session")
        sys.exit(1)

    if not SAMPLE_PROJECT.exists():
        print(f"ERROR: sample project not found at {SAMPLE_PROJECT}")
        sys.exit(1)

    install_json_diagnostic()

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    scratch_dir = REPO_ROOT / "generated_projects" / f"DebuggerAgentTest_{timestamp}"
    shutil.copytree(SAMPLE_PROJECT, scratch_dir)
    print(f"Scratch project created at: {scratch_dir}")

    app_py = scratch_dir / "app.py"
    original = app_py.read_text(encoding="utf-8")
    if ANCHOR_LINE not in original:
        print(f"ERROR: expected anchor line not found in app.py: {ANCHOR_LINE!r}")
        sys.exit(1)
    injected = original.replace(
        ANCHOR_LINE,
        ANCHOR_LINE
        + "\n\n"
        + "# --- INJECTED_TEST_FAILURE: intentional bug for debugger-agent verification harness ---\n"
        + f'raise RuntimeError("{INJECTED_MARKER}: forced failure for debugger-agent verification test")\n'
        + "# --- end injected failure ---",
        1,
    )
    app_py.write_text(injected, encoding="utf-8")
    print("Injected guaranteed top-level failure into app.py")

    requirements_json = json.dumps(
        {
            "app_name": "DebuggerAgentTest",
            "description": "Mock weather checker used for debugger-agent verification.",
            "language": "python",
            "features": ["random weather value per city"],
        }
    )
    architecture = {
        "project_name": "DebuggerAgentTest",
        "project_type": "streamlit_app",
        "folders": [],
        "files": ["app.py", "requirements.txt", "README.md"],
    }
    state = {
        "user_request": "Build a mock weather checker application using streamlit (debugger-agent verification harness)",
        "requirements": requirements_json,
        "architecture": architecture,
        "project_path": str(scratch_dir),
        "generated_files": {},
        "fixed_files": {},
        "execution_status": "",
        "execution_output": "",
        "log_file": "",
        "log_analysis": {},
        "retry_count": 0,
        "streamlit_pid": None,
    }

    try:
        # ---------------- Round 1: failure detection ----------------
        state.update(execution_agent(state))
        log_path = Path(state["log_file"])
        port1 = int(state["execution_output"].rsplit(":", 1)[-1])
        print(f"Driving a real browser session against http://localhost:{port1}/ "
              "so Streamlit actually executes app.py...")
        drive_browser_session(port1)

        elapsed = wait_for_marker(log_path, INJECTED_MARKER, extra_seconds=5)
        log_text = log_path.read_text(encoding="utf-8", errors="ignore")
        marker_present = INJECTED_MARKER in log_text
        traceback_present = "Traceback" in log_text
        if elapsed == 0.0:
            fragilities["2_five_second_sleep_sufficiency"] = "sufficient, marker present within 5s"
        elif elapsed is not None:
            fragilities["2_five_second_sleep_sufficiency"] = (
                f"TRIGGERED: marker only appeared {elapsed + 5:.1f}s after launch, "
                "5s fixed sleep was not enough on this run"
            )
        else:
            fragilities["2_five_second_sleep_sufficiency"] = (
                "TRIGGERED: marker never appeared within 10s"
            )
        record(
            "Round1 execution_agent produced traceback with injected marker",
            marker_present and traceback_present,
            f"marker_present={marker_present} traceback_present={traceback_present}",
        )

        round1_log = scratch_dir / "streamlit_round1.log"
        shutil.copyfile(log_path, round1_log)

        try:
            state.update({"log_analysis": laa.log_analyzer_agent(state)["log_analysis"]})
            analysis = state["log_analysis"]
            files = analysis.get("files", [])
            names = [Path(f["path"]).name for f in files if "path" in f]
            has_app_py = "app.py" in names
            has_nested_path = any(
                ("/" in f.get("path", "") or "\\" in f.get("path", "")) for f in files
            )
            if has_nested_path:
                fragilities["3_subdirectory_flattening"] = (
                    "TRIGGERED: log_analyzer returned a nested path for a flat project"
                )
            record(
                "Round1 log_analyzer_agent detected status=failed, identified app.py",
                analysis.get("status") == "failed" and has_app_py,
                f"status={analysis.get('status')!r} files={names} "
                f"root_cause={analysis.get('root_cause')!r} error_type={analysis.get('error_type')!r}",
            )
        except Exception as e:
            record("Round1 log_analyzer_agent detected status=failed, identified app.py", False, repr(e))

        decision1 = route_after_execution(state)
        record("route_after_execution -> 'developer'", decision1 == "developer", f"got {decision1!r}")

        # ---------------- Round 1 fix ----------------
        try:
            dev_result = developer_agent(state)
            state.update(dev_result)
            patched = app_py.read_text(encoding="utf-8")
            marker_gone = INJECTED_MARKER not in patched
            record(
                "developer_agent patched app.py without KeyError, retry_count=1",
                marker_gone and state.get("retry_count") == 1,
                f"retry_count={state.get('retry_count')} marker_gone={marker_gone}",
            )
        except KeyError as e:
            fragilities["4_keyerror_on_missing_fields"] = f"TRIGGERED: KeyError({e})"
            record("developer_agent patched app.py without KeyError, retry_count=1", False, repr(e))

        # ---------------- Round 2: success detection ----------------
        state.update(execution_agent(state))
        log_path = Path(state["log_file"])
        port2 = int(state["execution_output"].rsplit(":", 1)[-1])
        print(f"Driving a real browser session against http://localhost:{port2}/ "
              "so Streamlit actually re-executes the patched app.py...")
        drive_browser_session(port2)
        log_text2 = log_path.read_text(encoding="utf-8", errors="ignore")
        round2_log = scratch_dir / "streamlit_round2.log"
        shutil.copyfile(log_path, round2_log)
        clean = INJECTED_MARKER not in log_text2 and "Traceback" not in log_text2
        record("Round2 execution_agent log clean of injected marker", clean, f"clean={clean}")

        try:
            state.update({"log_analysis": laa.log_analyzer_agent(state)["log_analysis"]})
            analysis2 = state["log_analysis"]
            success = analysis2.get("status") == "success"
            if not success:
                print(
                    "NOTE: round-2 status is not 'success' -- if the loop mechanics above passed, "
                    "this indicates the LLM's patch did not fully fix the app (a code-generation "
                    "quality issue), not a debugger-agent-loop bug."
                )
            record(
                "Round2 log_analyzer_agent detected status=success",
                success,
                f"status={analysis2.get('status')!r} root_cause={analysis2.get('root_cause')!r}",
            )
        except Exception as e:
            record("Round2 log_analyzer_agent detected status=success", False, repr(e))

        decision2 = route_after_execution(state)
        record("route_after_execution -> END", decision2 == END, f"got {decision2!r}")

    finally:
        kill_pid(state.get("streamlit_pid"))

    print("\n" + "=" * 72)
    print("DEBUGGER-AGENT VERIFICATION SUMMARY")
    print("=" * 72)
    for stage, passed, detail in results:
        status = "PASS" if passed else "FAIL"
        line = f"[{status}] {stage}"
        if detail:
            line += f" -- {detail}"
        print(line)
    print("-" * 72)
    for key, val in fragilities.items():
        print(f"Fragility {key}: {val}")
    print("-" * 72)
    print(f"Scratch project left at: {scratch_dir}")
    print(f"  round1 log: {scratch_dir / 'streamlit_round1.log'}")
    print(f"  round2 log: {scratch_dir / 'streamlit_round2.log'}")
    print(f"  final app.py: {app_py}")
    print("=" * 72)

    all_passed = all(p for _, p, _ in results)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
