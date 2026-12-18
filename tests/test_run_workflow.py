"""Runs the real ComfyUI with built-in nodes that need no weights."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
IMAGE = {"class_type": "EmptyImage", "inputs": {"width": 16, "height": 16, "batch_size": 1, "color": 255}}


@unittest.skipUnless((PROJECT / "configs/mac.local.yaml").exists(), "ComfyUI is not configured on this machine")
class RunWorkflowTest(unittest.TestCase):
    def run_graph(self, graph):
        with tempfile.TemporaryDirectory() as folder:
            workflow = Path(folder) / "workflow.json"
            workflow.write_text(json.dumps(graph))
            done = subprocess.run([sys.executable, PROJECT / "scripts/run_workflow.py", workflow, "--output", f"{folder}/out"],
                                  capture_output=True, text=True, timeout=300)
            return done, [p.name for p in Path(folder, "out").glob("*.png")]

    def test_saves_output(self):
        done, images = self.run_graph({"1": IMAGE, "2": {"class_type": "SaveImage", "inputs": {"images": ["1", 0], "filename_prefix": "t"}}})
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertEqual(len(images), 1)

    def test_rejected_workflow_fails(self):
        done, images = self.run_graph({"1": {"class_type": "NoSuchNode", "inputs": {}}})
        self.assertEqual(done.returncode, 1)
        self.assertIn("workflow rejected", done.stderr)
        self.assertEqual(images, [])

    def test_node_error_fails(self):
        # valid when submitted, but the crop leaves nothing to save
        done, _ = self.run_graph({"1": IMAGE, "2": {"class_type": "ImageFromBatch", "inputs": {"image": ["1", 0], "batch_index": 0, "length": 1}},
                                  "3": {"class_type": "ImageScaleBy", "inputs": {"image": ["2", 0], "upscale_method": "lanczos", "scale_by": 0.01}},
                                  "4": {"class_type": "SaveImage", "inputs": {"images": ["3", 0], "filename_prefix": "t"}}})
        self.assertEqual(done.returncode, 1, done.stderr[-2000:])
        self.assertIn("workflow failed", done.stderr)


if __name__ == "__main__":
    unittest.main()
