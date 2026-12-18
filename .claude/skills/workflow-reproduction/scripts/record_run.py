#!/usr/bin/env python3
"""Run one inference command unchanged and keep experiments/runs/<id>/record.json beside its log.

The record exists before the command starts. Its status is one of:
  running       not finished yet
  succeeded     exit 0, the pinned model was loaded and the outputs are readable
  unverified    exit 0, but one of those could not be shown; see "problems"
  failed        the command ended with an error
  start_failed  the command never ran
  interrupted   stopped by Ctrl-C or a signal
  abandoned     the recorder itself died; set by the next run on the same machine
Only "succeeded" returns 0.
"""
import argparse
import ast
import hashlib
import json
import os
import platform
import re
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PROJECT))
from scripts import checkpoints
from scripts.checkpoints import ModelError

HOST = hashlib.sha256(platform.node().encode()).hexdigest()[:12]  # records are committed, so no computer name
PROVENANCE = Path(__file__).resolve().with_name("provenance")
TENSORS = (".safetensors", ".pth", ".pt", ".pkl", ".ckpt", ".bin", ".onnx")  # tokenizers load outside Python
IMAGES, VIDEOS = (".png", ".jpg", ".jpeg"), (".mp4", ".avi", ".mov")
SETTINGS = {"GPU_memory_mode", "ulysses_degree", "ring_degree", "enable_teacache", "teacache_threshold",
            "num_skip_start_steps", "teacache_offload", "config_path", "model_name", "sampler_name",
            "transformer_path", "vae_path", "lora_path", "guidance_scale", "seed", "num_inference_steps",
            "lora_weight", "save_path", "use_repaint", "no_all_frame", "cloth_id_book", "video_id", "subdir",
            "video_length", "fps", "start_frame", "end_frame"}


def output_of(*command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=60, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def settings(script):
    """Literal parameters assigned in the script. The upstream scripts have no CLI flags."""
    found = {}
    for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in SETTINGS:
            try:
                found.setdefault(node.targets[0].id, ast.literal_eval(node.value))
            except ValueError:
                pass
    return found


def poll_vram(stop, peak):
    while not stop.wait(1):
        used = output_of("nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits")
        if used is None:
            return
        for index, value in enumerate(used.splitlines()):
            peak[str(index)] = max(peak.get(str(index), 0), int(value))


def snapshot(folder):
    return {p: p.stat().st_mtime_ns for p in folder.rglob("*") if p.is_file()} if folder.is_dir() else {}


class Interrupted(BaseException):
    pass


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def close_abandoned(records):
    # shortcut: a reused process id keeps a dead record "running", compare start times if that ever happens.
    for path in records.glob("*/record.json"):
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if old.get("status") == "running" and old.get("host") == HOST and not alive(old["pid"]):
            old.update(status="abandoned", problems=["the recorder stopped without finishing this record"])
            checkpoints.write_json(path, old)


def stop_process(process):
    """End the command and everything it started."""
    for number, patience in ((signal.SIGTERM, 15), (signal.SIGKILL, None)):
        try:
            os.killpg(process.pid, number)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            return process.wait(patience)
        except subprocess.TimeoutExpired:
            pass


def loaded_model(requested, folder, opened):
    """Compare the model files the command opened with the manifest. Returns (model facts, problems)."""
    entries = checkpoints.MODELS[requested]["files"]
    expected = {(folder / name).resolve(): name for name in entries}
    known = {entry["sha256"]: f"{model}/{name}" for model, data in checkpoints.MODELS.items()
             for name, entry in data["files"].items()}
    loaded, others, problems = {}, {}, []
    for path in opened:
        try:
            if path in expected:
                checkpoints.verify(path, entries[expected[path]])  # again, in case it changed during the run
                loaded[expected[path]] = entries[expected[path]]["sha256"]
                continue
            digest = checkpoints.sha256(path)
        except (OSError, ModelError) as error:
            problems.append(f"loaded model file could not be verified: {path}: {error}")
            continue
        others[str(path)] = {"sha256": digest, "pinned_as": known.get(digest)}
        if digest not in known:
            problems.append(f"loaded a model file that is not pinned: {path}")
    if missing := [name for name in entries if name.endswith(TENSORS) and name not in loaded]:
        problems.append(f"requested model files were not loaded: {', '.join(missing)}")
    return {"loaded": loaded, "other_files_loaded": others}, problems


def output_problem(path):
    """Why an image or video is unusable, or None. Quality is judged by a person, not here."""
    import cv2
    if path.suffix.lower() in IMAGES:
        pictures = iter([cv2.imread(str(path))])
        read = lambda: next(pictures, None)
    else:
        capture = cv2.VideoCapture(str(path))
        read = lambda: capture.read()[1]
    count, varied = 0, False
    while (frame := read()) is not None:
        count += 1
        varied = varied or frame.std() >= 1
    return "cannot be read" if not count else None if varied else "is one flat colour"


def check_outputs(new, folder, patterns):
    media = [p for p in new if p.suffix.lower() in IMAGES + VIDEOS]
    problems = [] if media else ["no new image or video"]
    for pattern in patterns:
        if not set(new) & set(folder.glob(pattern)):
            problems.append(f"no new output matches {pattern}")
    return problems + [f"output {p} {reason}" for p in media if (reason := output_problem(p))]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True)
    parser.add_argument("--weights", choices=checkpoints.MODELS, required=True, help="the model this command should load")
    parser.add_argument("--gpu-usd-per-hour", type=float, help="price shown at deployment")
    parser.add_argument("--outputs", type=Path, default=Path("samples"))
    parser.add_argument("--expect", action="append", default=[], metavar="GLOB", help="a new file in --outputs must match; repeatable")
    parser.add_argument("--records", type=Path, default=PROJECT / "experiments/runs")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- python <script> ...")
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("give the command after --")

    close_abandoned(args.records)
    start = datetime.now(timezone.utc)
    folder = (args.records / f"{start:%Y%m%dT%H%M%S%fZ}-{args.name}").resolve()
    folder.mkdir(parents=True)
    pinned = checkpoints.MODELS[args.weights]
    record = {
        "name": args.name, "status": "running", "problems": [], "started_utc": start.isoformat(), "host": HOST,
        "pid": os.getpid(), "child_pid": None, "command": command, "exit_code": None,
        "model": {"requested": {"name": args.weights, **{key: pinned[key] for key in ("repo", "revision", "license")}},
                  "verified_before_run": False, "loaded": {}, "other_files_loaded": {}},
        "quality": None,  # filled in by fashion-video-evaluator
    }

    def save(**changes):
        record.update(changes)
        public = json.loads(json.dumps(record).replace(str(Path.home()), "~"))  # no user name either
        checkpoints.write_json(folder / "record.json", public)

    def interrupt(number, _):
        raise Interrupted(signal.Signals(number).name)

    save()
    # A signal that is already ignored stays ignored, so nohup keeps working.
    previous = {number: signal.signal(number, interrupt) for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
                if signal.getsignal(number) != signal.SIG_IGN}
    opened_log, peak, stop = folder / "opened-files.txt", {}, threading.Event()
    poller = threading.Thread(target=poll_vram, args=(stop, peak), daemon=True)
    process = clock = before = None
    status, problems, code = "start_failed", [], None
    try:
        scripts = [Path(part) for part in command if part.endswith(".py") and Path(part).is_file()]
        diff = output_of("git", "diff", "HEAD")
        if diff:
            (folder / "code.diff").write_text(diff + "\n")
        is_python = Path(command[0]).name.startswith("python")
        save(code={"commit": output_of("git", "rev-parse", "HEAD"), "remote": re.sub(r"//[^/@]+@", "//", output_of("git", "remote", "get-url", "origin") or ""),
                   "dirty": bool(output_of("git", "status", "--porcelain")),
                   "scripts": {str(s): {"sha256": hashlib.sha256(s.read_bytes()).hexdigest(), "settings": settings(s)} for s in scripts}},
             environment={"platform": platform.platform(),
                          "packages": (output_of(command[0], "-m", "pip", "freeze") or "").splitlines() if is_python else None,
                          "gpu": output_of("nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader")})
        # The baseline runs from an upstream checkout with its own weights folder.
        weights = Path(pinned["dir"]).resolve()
        weights = weights if weights.is_dir() else checkpoints.folder(args.weights)
        for name, entry in pinned["files"].items():
            checkpoints.verify(weights / name, entry)
        record["model"]["verified_before_run"] = True
        before = snapshot(args.outputs)
        path = os.pathsep.join(filter(None, [str(PROVENANCE), os.environ.get("PYTHONPATH")]))
        with (folder / "run.log").open("w", encoding="utf-8") as log:
            clock = time.monotonic()
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                                       start_new_session=True, env={**os.environ, "PYTHONPATH": path, "TRYON_OPENED_FILES": str(opened_log)})
            status = "failed"
            save(child_pid=process.pid)
            poller.start()
            for line in process.stdout:
                sys.stdout.write(line)
                log.write(line)
                log.flush()
            code = process.wait()
    except Interrupted as error:
        status, problems = "interrupted", [f"stopped by {error}"]
    except ModelError as error:
        problems = [f"{error.code}: {error.details.get('path', '')} {error}"]
    except Exception as error:
        problems = [f"{type(error).__name__}: {error}"]
    seconds = 0 if clock is None else time.monotonic() - clock
    for number in previous:
        signal.signal(number, signal.SIG_IGN)  # the rest must finish
    try:
        if process and process.poll() is None:
            code = stop_process(process)
        if process:
            process.stdout.close()
        stop.set()
        if poller.ident:
            poller.join()
        new = [] if before is None else sorted(p for p, stamp in snapshot(args.outputs).items() if before.get(p) != stamp)
        record.update(exit_code=code, duration_seconds=round(seconds, 1),
                      peak_vram_mib=peak or None,  # whole device, sampled once a second
                      gpu_usd_per_hour=args.gpu_usd_per_hour,
                      estimated_gpu_usd=None if args.gpu_usd_per_hour is None else round(seconds / 3600 * args.gpu_usd_per_hour, 4),
                      outputs={str(p): checkpoints.sha256(p) for p in new})
        save(status=status, problems=problems)  # the outcome is safe before the slower checks below
        if process and status != "interrupted":
            try:
                opened = sorted({Path(line) for line in opened_log.read_text().splitlines()}) if opened_log.exists() else []
                model, doubts = loaded_model(args.weights, weights, opened)
                record["model"].update(model)
                doubts += check_outputs(new, args.outputs, args.expect)
            except Exception as error:
                doubts = [f"the checks after the run failed: {type(error).__name__}: {error}"]
            if code == 0 and not problems:
                status, problems = ("unverified", doubts) if doubts else ("succeeded", [])
            elif code:
                problems = [*problems, f"exit code {code}"]
        opened_log.unlink(missing_ok=True)
        save(status=status, problems=problems)
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)
    print(f"{status}, exit {code}, {seconds:.0f} s, {len(new)} outputs -> {folder / 'record.json'}")
    for problem in problems:
        print(" ", problem)
    return 0 if status == "succeeded" else code or 1


if __name__ == "__main__":
    sys.exit(main())
