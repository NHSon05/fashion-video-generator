import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / ".claude/skills/workflow-reproduction/scripts"))
import record_run
from scripts import checkpoints

LOCAL = PROJECT / "configs/mac.local.yaml"
IN_CHILD = "import subprocess, sys; sys.exit(subprocess.run([sys.executable, '-c', sys.argv[1], *sys.argv[2:]]).returncode)"
PICTURE = "; import cv2, numpy; cv2.imwrite(sys.argv[2], numpy.random.randint(0, 255, (8, 8, 3), 'uint8'))"


class RecordRunTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        (self.root / "out").mkdir()

    def record(self, name, *command):
        """Record a command that should load the model file `name`. Returns (exit code, record)."""
        path = self.root / name
        if path.suffix == ".safetensors":
            import torch
            from safetensors.torch import save_file
            save_file({"x": torch.zeros(1)}, path)
        else:
            path.write_bytes(b"not a real model")
        pin = {"size": path.stat().st_size, "sha256": checkpoints.sha256(path)}
        model = {"repo": "r", "revision": "v", "license": "l", "dir": str(self.root), "files": {name: pin}}
        with mock.patch.dict(checkpoints.MODELS, {"fake": model}), contextlib.redirect_stdout(io.StringIO()):
            code = record_run.main(["--name", "t", "--weights", "fake", "--records", str(self.root / "runs"),
                                    "--outputs", str(self.root / "out"), "--", *command])
        (path,) = (self.root / "runs").glob("*/record.json")
        return code, json.loads(path.read_text())

    def in_child(self, name, code):
        """Run code in a process started by the recorded command, as run_workflow.py starts ComfyUI."""
        return self.record(name, sys.executable, "-c", IN_CHILD, "import sys; " + code + PICTURE,
                           str(self.root / name), str(self.root / "out/a.png"))

    def test_command_that_cannot_start_is_recorded(self):
        code, record = self.record("m.safetensors", str(self.root / "no-such-program"))
        self.assertNotEqual(code, 0)
        self.assertEqual(record["status"], "start_failed")
        self.assertTrue(record["problems"])

    def test_print_leaves_loaded_model_blank(self):
        code, record = self.record("m.safetensors", sys.executable, "-c", "print(1)")
        self.assertNotEqual(code, 0)
        self.assertEqual(record["status"], "unverified")
        self.assertEqual(record["model"]["requested"]["name"], "fake")
        self.assertEqual(record["model"]["loaded"], {})

    def test_failing_command_is_recorded(self):
        code, record = self.record("m.safetensors", sys.executable, "-c", "raise SystemExit(3)")
        self.assertEqual((code, record["status"], record["exit_code"]), (3, "failed", 3))

    def test_safetensors_loaded_by_child(self):
        code, record = self.in_child("m.safetensors", "import safetensors.torch; safetensors.torch.load_file(sys.argv[1])")
        self.assertEqual((code, record["status"], record["problems"]), (0, "succeeded", []))
        self.assertIn("m.safetensors", record["model"]["loaded"])

    def test_onnx_opened_by_child(self):
        _, record = self.in_child("m.onnx", "import contextlib, onnxruntime\n"
                                  "with contextlib.suppress(Exception): onnxruntime.InferenceSession(sys.argv[1])\n0")
        self.assertIn("m.onnx", record["model"]["loaded"])

    @unittest.skipUnless(LOCAL.exists(), "ComfyUI is not configured on this machine")
    def test_comfyui_loader_in_child(self):
        comfy = yaml.safe_load(LOCAL.read_text())["comfyui"]["path"]
        _, record = self.in_child("m.safetensors", f"sys.path.insert(0, {comfy!r}); import comfy.utils; comfy.utils.load_torch_file(sys.argv[1])")
        self.assertEqual((record["status"], record["problems"]), ("succeeded", []))


if __name__ == "__main__":
    unittest.main()
