#!/usr/bin/env python3
"""Start ComfyUI, run one API-format workflow, then stop ComfyUI. Exit 0 only if the workflow finished.

Run it with ComfyUI's Python, under record_run.py. Images and videos are read from assets/.
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml

PROJECT = Path(__file__).resolve().parents[1]


def request(url, data=None):
    body = None if data is None else json.dumps(data).encode()
    with urllib.request.urlopen(urllib.request.Request(url, body, {"Content-Type": "application/json"}), timeout=30) as reply:
        return json.load(reply)


def wait_for(server, check, seconds=None):
    """Poll until check() returns something. Stop if the server dies or the time runs out."""
    end = None if seconds is None else time.monotonic() + seconds
    while True:
        if server.poll() is not None:
            raise RuntimeError(f"ComfyUI stopped, exit {server.returncode}")
        try:
            if result := check():
                return result
        except urllib.error.HTTPError:
            raise
        except OSError:
            pass  # not listening yet, or too busy to answer
        if end and time.monotonic() > end:
            raise RuntimeError("ComfyUI did not start in time")
        time.sleep(0.5)


def run(server, url, graph):
    wait_for(server, lambda: request(f"{url}/system_stats"), seconds=600)
    try:
        queued = request(f"{url}/prompt", {"prompt": graph})
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"workflow rejected: {error.read().decode(errors='replace')}") from error
    if queued.get("node_errors"):
        raise RuntimeError(f"workflow rejected: {json.dumps(queued['node_errors'])}")
    key = queued["prompt_id"]
    status = wait_for(server, lambda: request(f"{url}/history/{key}").get(key))["status"]
    if status["status_str"] != "success":
        raise RuntimeError(f"workflow failed: {json.dumps(status['messages'][-1])}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("workflow", type=Path, help="JSON saved with Export (API)")
    parser.add_argument("--output", type=Path, required=True, help="folder for results, such as outputs/A0")
    args = parser.parse_args(argv)
    graph = json.loads(args.workflow.read_text(encoding="utf-8"))
    comfy = yaml.safe_load((PROJECT / "configs/mac.local.yaml").read_text(encoding="utf-8"))["comfyui"]["path"]
    args.output.mkdir(parents=True, exist_ok=True)
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    server = subprocess.Popen(
        [sys.executable, "main.py", "--listen", "127.0.0.1", "--port", str(port), "--disable-auto-launch",
         "--input-directory", str(PROJECT / "assets"), "--output-directory", str(args.output.resolve())],
        cwd=comfy, env={**os.environ, "HF_HUB_OFFLINE": "1"})  # a node must not download weights by itself
    try:
        run(server, f"http://127.0.0.1:{port}", graph)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        server.terminate()
        try:
            server.wait(15)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
    return 0


if __name__ == "__main__":
    sys.exit(main())
