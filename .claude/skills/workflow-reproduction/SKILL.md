---
name: workflow-reproduction
description: Runs the official MagicTryOn video try-on baseline step by step from a clean upstream checkout and records settings, seed, duration, peak VRAM, cost and quality. Use when reproducing the official result, running or repeating an experiment, benchmarking, or checking how far the reproduction has got.
---

# Workflow reproduction

## When to use

Use for any recorded run: the baseline first, then benchmarks and single-change experiments.

## Responsibilities

- Reproduce the official 14B video workflow **before** changing anything.
- Record every run, including failures.
- Move to the next gate only when the current one has passed.

## Gates

| Gate | Where | Done when |
|---|---|---|
| 0. Ready | Mac | sample inputs pass `check_inputs.py`; license position accepted by the user |
| 1. Environment | GPU | versions match the pins; `check_weights.py --hash` prints `OK` |
| 2. Smoke test | GPU | one official clip finishes; peak VRAM and time are recorded |
| 3. Baseline | GPU | `predict_video_tryon_up.py` finishes unmodified; a human confirms the quality |
| 4. Custom clip | Mac, then GPU | own inputs pass; `predict_video_tryon_customize.py` gives a reviewed result |
| 5. Experiments | GPU | one change at a time, each compared with gate 3 |

Renting a GPU (gates 1 to 5) and downloading weights each need explicit approval.

## Set up on the GPU machine

Use two checkouts: the untouched upstream code, and this repo for its tools.

```bash
cd /workspace
git clone https://github.com/vivoCameraResearch/Magic-TryOn upstream
git -C upstream checkout 0ef4b17869d9cccc86c61f5b7ec656d365e0ae82
cd upstream
python3.12 -m venv /workspace/venv && source /workspace/venv/bin/activate
pip install torch==2.2.0 torchvision==0.17.0 --index-url https://download.pytorch.org/whl/cu121
```

Then install the remaining dependencies. The README uses `pip install -r requirements.txt`, which also builds
flash-attn and Detectron2. `studio/requirements-gpu.txt` in this repo is a shorter list for the 14B path, not yet
tested on a GPU here. Record which one you used, and take build failures to `pytorch-cuda-debugger`.

Weights go in `upstream/weights/MagicTryOn_14B_V1` (`model-weight-manager`).

## Gate 2: one clip

Follow the [GPU smoke-test checklist](references/gpu-smoke-test.md).

The official script renders 20 clips and has no flags. Copy it and change only the two lists:

```bash
cp inference/video_tryon/predict_video_tryon_up.py inference/video_tryon/smoke_up.py
```

In `smoke_up.py` set `cloth_id_book = ["00345_00.jpg"]` and `video_id = ["1219222_detail.mp4"]`.
This is the first pair of the full run, so with the same seed it should match that run's first clip.
Confirm with `diff` that nothing else changed.

```bash
export PROJECT=/workspace/Magic-TryOn   # this repo
python $PROJECT/.claude/skills/workflow-reproduction/scripts/record_run.py \
  --name smoke-up --weights MagicTryOn_14B_V1 --gpu-usd-per-hour <price> --expect '**/*.mp4' \
  -- python inference/video_tryon/smoke_up.py
```

## Gate 3: baseline

Estimate the cost from gate 2, which is about 20 times its render time, and get approval. Then run the same wrapper with
`-- python inference/video_tryon/predict_video_tryon_up.py`.

## What gets recorded

`experiments/runs/<time>-<name>/` holds `record.json`, `run.log` and, if code changed, `code.diff`. The wrapper fills in
command, commit, script settings and seed, packages, GPU, duration, peak VRAM, estimated cost and output hashes. Add the
quality section with `fashion-video-evaluator`.

The record exists from the start with `status: running`. It ends as `succeeded`, `unverified`, `failed`,
`start_failed` or `interrupted`; `problems` says why. A record left behind by a crash becomes `abandoned` at the next
run on that machine. `succeeded` needs exit code 0, every tensor file of the requested model opened and matching its
SHA-256, and readable outputs. It says nothing about quality.

`model.requested` is what you asked for. `model.loaded` lists files the command really opened, seen through a small hook
(`scripts/provenance/`) added by `PYTHONPATH`. Opening a file is strong evidence of loading it, not proof. ONNX files
are seen when ONNX Runtime opens them, not OpenCV. Tokenizer files open outside Python and are not listed.

Limits: peak VRAM is sampled once a second for the whole GPU, so short spikes can be missed and other processes
count. The first run hashes all weights before starting, which takes minutes for 14B. Untracked files such as
`smoke_up.py` are hashed but do not appear in `code.diff`.

## Comparing two runs

1. Commit, packages, GPU model, weights, settings and clip order should match, except for the one change.
2. Equal output hashes prove equality. Different hashes do not prove failure: GPU kernels and video encoding can
   vary. Compare the frames.

## Troubleshooting

| Symptom | Action |
|---|---|
| Same seed, different clip | Order in the loop. The generator is seeded once per run |
| `outputs` is empty | Wrong working directory, or the script saves outside `samples/`. Pass `--outputs` |
| `peak_vram_mib` is null | No `nvidia-smi`, as on the Mac |
| Run interrupted | The record says `interrupted` and the whole process group is stopped. Keep it |

## Mac smoke test, optional

`studio/` runs the 1.3B model locally. It checks plumbing, never quality, and passes no gate.

## Validation

- `status` is `succeeded` and `quality` is filled in.
- For gates 2 and 3, `git -C upstream diff` is empty.
- `git status` shows no videos or weights staged.

## References

- [Repository facts](../magic-tryon-expert/references/repository-facts.md)
- [Experiment rules](../../rules/experiment-reproducibility.md)
- README section "Demo Inference"
