"""Cross-platform app launcher: start the local server and open a browser.

End users should double-click the OS wrapper (Start SF Tenant Buddy.command /
.bat / .sh) rather than typing uvicorn. This module is what those wrappers call.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}/"
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _venv_python() -> Path:
    if os.name == "nt":
        return PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    return PROJECT_ROOT / ".venv" / "bin" / "python"


def _fail(message: str) -> None:
    print(f"\nSF Tenant Buddy could not start.\n\n{message}\n", file=sys.stderr)
    if os.name == "nt":
        input("Press Enter to close…")
    else:
        input("Press Enter to close… ")
    raise SystemExit(1)


def _port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _wait_until_ready(process: subprocess.Popen[bytes], timeout_s: float = 60.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if process.poll() is not None:
            _fail(
                "The server exited before it became ready.\n"
                "Check that the corpus exists (python -m ingest.run) and the "
                "embedding model is installed (python -m ingest.download_model)."
            )
        if _port_open(HOST, PORT):
            return
        time.sleep(0.25)
    _fail(f"Timed out waiting for the server at {URL}")


def main() -> None:
    os.chdir(PROJECT_ROOT)
    python = _venv_python()
    if not python.is_file():
        _fail(
            f"Missing virtual environment at:\n  {PROJECT_ROOT / '.venv'}\n\n"
            "A maintainer needs to run install once:\n"
            "  python3 -m venv .venv\n"
            "  .venv/bin/pip install -e \".[ingest]\"   # macOS/Linux\n"
            "  .venv\\Scripts\\pip install -e \".[ingest]\"  # Windows\n"
            "  python -m ingest.download_model\n"
            "  python -m ingest.run"
        )

    build_dir = PROJECT_ROOT / "data" / "build"
    if not (build_dir / "manifest.json").is_file():
        _fail(
            "Corpus artifacts are missing from data/build/.\n"
            "Ask a maintainer to run:\n  python -m ingest.run"
        )

    model_dir = PROJECT_ROOT / "data" / "models" / "bge-small-en-v1.5"
    if not model_dir.is_dir():
        _fail(
            "Embedding model is missing from data/models/.\n"
            "Ask a maintainer to run:\n  python -m ingest.download_model"
        )

    if _port_open(HOST, PORT):
        print(f"SF Tenant Buddy looks like it is already running at {URL}")
        webbrowser.open(URL)
        print("Browser opened. You can close this window.")
        if os.name == "nt":
            input("Press Enter to close…")
        return

    print("Starting SF Tenant Buddy…")
    print(f"When it is ready, your browser will open to {URL}")
    print("Leave this window open while you use the tool. Close it to quit.\n")

    process = subprocess.Popen(
        [
            str(python),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            HOST,
            "--port",
            str(PORT),
        ],
        cwd=str(PROJECT_ROOT),
    )

    try:
        _wait_until_ready(process)
        webbrowser.open(URL)
        print("Ready. Close this window (or press Ctrl+C) to stop the app.\n")
        process.wait()
    except KeyboardInterrupt:
        print("\nStopping…")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
