# GPU smoke-test checklist

Nothing here has been run yet. Until every box is ticked with a record to prove it, the project is not ready for
production. Renting the GPU and downloading weights each need approval first.

## Before paying for a GPU (Mac)

- [ ] Both test commands in `CLAUDE.md` pass.
- [ ] `check_inputs.py ... --min-frames 85 --frames 20:85` prints `OK` for the smoke clip.
- [ ] The noncommercial license is accepted for this use.

## Environment (GPU)

- [ ] An automatic stop time is set.
- [ ] `studio.test_reliability` passes with torch 2.2.0 and CUDA 12.1.
- [ ] `check_weights.py <model> --hash` prints `OK` for `MagicTryOn_14B_V1`, `mask` and `densepose`.

## Official baseline (clean upstream checkout)

- [ ] `smoke_up.py` ends as `succeeded`; `model.loaded` lists the transformer, VAE, text encoder and image encoder.
- [ ] Duration, peak VRAM and cost are in the record. They are unknown today.
- [ ] A person has watched the clip and filled in `quality`.

## This repo's preprocessing (GPU)

- [ ] `studio.test_models` passes.
- [ ] `studio/densepose.py --folder <job> --device cuda` finds the same frames valid as on the Mac.
- [ ] A portrait, a landscape and a phone-rotated clip each render with normal proportions.
- [ ] A clip where the person leaves the frame stops with `invalid_pose` or `invalid_input` before the 14B model loads.

## Failures (GPU)

- [ ] A real CUDA out-of-memory error is reported as `out_of_memory`, not as a bad video.
- [ ] `kill -TERM` on the recorder leaves an `interrupted` record and frees the VRAM (`nvidia-smi`).
