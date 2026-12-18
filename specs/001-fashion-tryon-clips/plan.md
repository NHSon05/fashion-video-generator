# Implementation Plan: Three fashion try-on clips

**Branch**: `001-fashion-tryon-clips` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

A0 animates a dressed photo with a DWPose sequence through Wan 2.1 Fun Control 1.3B in ComfyUI. A1 makes a CatVTON
still per dress and sends it through the unchanged A0 graph. MagicTryOn is an optional comparison.

## Technical Context

**Language/Version**: Python 3.12.9

**Primary Dependencies**: ComfyUI v0.49.2 (`configs/mac.yaml`). DWPose custom node. CatVTON is not installed yet

**Storage**: Files. Weights in `models/`, media in `assets/` and `outputs/`, records in `experiments/runs/`

**Testing**: Standard-library `unittest` with fake data and no weights

**Target Platform**: M1 Pro, 32 GB, MPS. Fallback: a rented Linux RTX 4090 24 GB, untested with this workflow

**Project Type**: Experiment repository with small command-line scripts

**Performance Goals**: None set. Measure the 17-frame run, then agree an acceptable time

**Constraints**: Batch 1, 288 × 512, 16 fps, 17 then 49 frames, cloud cap 300,000 đ (proposed)

**Scale/Scope**: 1 model, 1 motion, 3 dresses

## Constitution Check

| Principle | Status |
|---|---|
| I. Reproducible | Pass: `record_run.py` works and is tested (T006–T009) |
| II. Pinned models | Ready: pins are added as each download is approved (T014, T019, T027) |
| III. Mac first | Pass |
| IV. Consent | Clips confirmed by the owner (T011); photos still to confirm (T012, T025) |
| V. Human judgment | Pass: review tasks belong to the owner |
| VI. Smallest change | Pass |

No inference runs on a photo until its consent is confirmed.

## Decisions

- **Recorder**: `record_run.py` and `check_weights.py` import `studio`, which exists only in Magic-TryOn. `scripts/checkpoints.py`
  replaces the parts they used, so nothing is imported across repos.
- **Running ComfyUI under the recorder**: the recorder watches one command, but ComfyUI is a server. A small script
  starts the server, submits one workflow, waits and stops it, so model loading happens inside the recorded command.
  Tests prove this on the Mac; on CUDA, ComfyUI can load safetensors another way, so check again there.
- **Video input**: use the built-in `LoadVideo`; no extra video node pack.
- **Text encoder**: the ComfyUI template uses UMT5 FP8, a possible problem on MPS. Compare with FP16 before downloading.
- **Masks**: made by hand for this round, so no automatic segmentation models.

## Project Structure

```text
configs/      mac.yaml, comfyui-mac-requirements.txt, models.yaml
scripts/      checkpoints.py, run_workflow.py, check_pose.py
tests/        test_*.py
workflows/    pose/, animation/, image-tryon/
experiments/  runs/<id>/record.json, comparison.md, decision.md
assets/ models/ outputs/   not in git
```

**Structure Decision**: keep the existing folders. ComfyUI stays beside this repo. The old Magic-TryOn
checkout was deleted by the owner on 2026-12-18; step 07 makes a clean one.
