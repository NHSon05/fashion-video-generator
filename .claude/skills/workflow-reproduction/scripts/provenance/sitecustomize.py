"""Started by record_run.py inside the recorded command: list the model files it opens for reading.

Upstream code stays unchanged. torch.load opens files through Python, which the audit hook sees. safetensors opens them
in Rust and ONNX Runtime in C++, so their entry points are wrapped as well.
"""
import os
import sys

LOG = os.environ.get("TRYON_OPENED_FILES")
SUFFIXES = (".safetensors", ".pth", ".pt", ".pkl", ".ckpt", ".bin", ".onnx")


def note(path):
    path = os.fsdecode(path) if isinstance(path, (str, bytes, os.PathLike)) else ""
    if path.lower().endswith(SUFFIXES):
        line = os.fsencode(os.path.realpath(path)) + b"\n"
        handle = os.open(LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(handle, line)
        finally:
            os.close(handle)


def hook(event, arguments):
    if event == "open" and not arguments[2] & (os.O_WRONLY | os.O_RDWR):
        note(arguments[0])


if LOG:
    sys.addaudithook(hook)
    try:
        import safetensors
    except ImportError:
        pass
    else:
        original = safetensors.safe_open

        def safe_open(filename, *args, **kwargs):
            note(filename)
            return original(filename, *args, **kwargs)

        safetensors.safe_open = safe_open
    try:
        import onnxruntime
    except ImportError:
        pass
    else:
        class InferenceSession(onnxruntime.InferenceSession):
            def __init__(self, path_or_bytes, *args, **kwargs):
                if isinstance(path_or_bytes, (str, os.PathLike)):
                    note(path_or_bytes)
                super().__init__(path_or_bytes, *args, **kwargs)

        onnxruntime.InferenceSession = InferenceSession

# Give way to the environment's own sitecustomize, if it has one.
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [entry for entry in sys.path if os.path.abspath(entry or ".") != here]
mine = sys.modules.pop("sitecustomize", None)
try:
    import sitecustomize
except ImportError:
    sys.modules["sitecustomize"] = mine
