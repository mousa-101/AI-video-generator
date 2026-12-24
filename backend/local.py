"""Manage one local llama server and run a CLI or API command against it."""

import argparse
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

from backend.director import available, port
from pipeline.media import MODELS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("module", choices=("cli", "serve", "test"))
    parser.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    target = "llama-server.exe" if os.name == "nt" else "llama-server"
    server = next((MODELS / "llama-b13707").rglob(target), None)
    if not server or not (MODELS / "qwen.gguf").is_file():
        sys.exit("Run python scripts/fetch_local.py --server first")
    with tempfile.TemporaryDirectory() as folder:
        key = Path(folder) / "local.key"
        os.environ["VIDEOAI_LLM_TOKEN"] = secrets.token_urlsafe(32)
        key.write_text(os.environ["VIDEOAI_LLM_TOKEN"], encoding="ascii")
        key.chmod(0o600)
        with (Path(folder) / "server.log").open("wb") as log:
            proc = subprocess.Popen(
                [
                    str(server),
                    "-m",
                    str(MODELS / "qwen.gguf"),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port()),
                    "-t",
                    str(args.threads),
                    "-np",
                    "1",
                    "-ngl",
                    "0",
                    "-c",
                    "8192",
                    "--api-key-file",
                    str(key),
                    "--no-ui",
                    "--alias",
                    "videoai-qwen",
                ],
                stdout=log,
                stderr=log,
            )
            try:
                for _ in range(120):
                    if proc.poll() is not None:
                        sys.exit(
                            "Server stopped. Check CPU compatibility, memory and port availability."
                        )
                    if available():
                        break
                    time.sleep(0.5)
                else:
                    sys.exit("Server startup timed out.")
                cmd = (
                    ["unittest", "discover", "-s", "tests", "-v"]
                    if args.module == "test"
                    else ["backend." + args.module]
                )
                sys.exit(subprocess.call([sys.executable, "-m", *cmd, *args.args]))
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=6)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()


if __name__ == "__main__":
    main()
