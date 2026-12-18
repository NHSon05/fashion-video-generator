# Experiment reproducibility

- Follow `docs/fashion-video-ai-plan.html`: A0 (Wan 2.1 Fun Control 1.3B in ComfyUI) is the first baseline, then A1.
- MagicTryOn is the optional comparison in step 07. Run its official baseline from a clean upstream checkout at
  `0ef4b17869d9cccc86c61f5b7ec656d365e0ae82`. Until that succeeds, do not edit that checkout's
  inference code in `magic_tryon/`, `inference/`, `magictryon_turbo/`, `turbo_inference/`, `config/` or `configs/`.
  Fix the environment instead.
- Run inference through `record_run.py`. Each record needs: command, commit and diff, settings, seed, model
  revision, packages, GPU, duration, peak VRAM, estimated cost and quality scores.
- Only `status: succeeded` counts as a successful run, and a person still judges quality.
- Keep failed runs. Never edit measured values afterwards.
- Change one variable per experiment, and compare with a recorded baseline.
- Keep clip order fixed. The official scripts seed once per run, so order changes results.
- Report measured values as measured, and say when a figure is an estimate or unknown.
- Commit `record.json`. Leave videos and images out of git.
