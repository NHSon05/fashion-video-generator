---
name: model-weight-manager
description: Locates, verifies and pins MagicTryOn checkpoints and their licenses, and prepares downloads for approval without starting them. Use when weights are missing or suspect, when someone asks to download a model, which checkpoint or revision to use, how large it is, or whether commercial use is allowed.
---

# Model weight manager

## When to use

Use before a run, before any download, and for every license question.

## Responsibilities

- Never start a download without explicit approval. Give the size, destination and free space first.
- Pin each model to a revision and verify it.
- Keep weights out of git.
- State the license limits whenever an output may be used outside research.

## Models

| Folder under `weights/` | Hugging Face repo | Size | Platform |
|---|---|---|---|
| `MagicTryOn_14B_V1` | `LuckyLiGY/MagicTryOn` | 49.6 GB | Linux CUDA, official baseline |
| `MagicTryOn_1.3B` | `LuckyLiGY/MagicTryOn-1.3B` plus shared files from the 14B repo | 19.8 GB | Mac smoke tests, already installed |
| `MagicTryOn_Turbo` | `LuckyLiGY/MagicTryOn-Turbo` | 6.3 GB | not runnable as released |

The preprocessing models `mask` (0.74 GB) and `densepose` (0.26 GB) go in `inference/customize/gen_mask/ckpt/`.

This repo pins its models in `configs/models.yaml`, which `check_weights.py` reads. The MagicTryOn models are not in it
yet. Repos, revisions, sizes and SHA-256 values for the three in the table are in the old manifest,
`.claude/skills/model-weight-manager/references/manifest.json` at commit `a4dd17b` of the Fitmotion GitHub repo. The
`mask` and `densepose` pins were never committed and must be made again. Meta publishes no SHA-256 for DensePose.
`MagicTryOn_Turbo` is our folder name; the upstream script expects its own placeholder paths.

## Workflow

1. Check what exists:
   ```bash
   python .claude/skills/model-weight-manager/scripts/check_weights.py MagicTryOn_14B_V1
   ```
2. If files are missing, run `df -h` and ask for approval with size, destination and license.
3. After approval, download **on the GPU machine**, not through the Mac:
   ```bash
   python studio/download_mac.py MagicTryOn_14B_V1     # any name in studio/models.json; works on Linux too
   ```
   It resumes, checks SHA-256, and only then moves the file into place. Files go into this repo's own folders, so
   link `weights/` into the upstream checkout for the baseline. The README uses `huggingface-cli` and also sets `HF_ENDPOINT=https://hf-mirror.com`,
   a third-party mirror. Leave it out unless huggingface.co is unreachable, and never send a token to it.
   The repos are not gated, so no token is needed.
4. Verify once with `--hash`. Later checks can use sizes only.

### Commands that download by themselves

- `get_garment_caption.py`: Qwen2.5-VL-7B-Instruct
- DensePose `apply_net.py`, if you pass it a URL. Use `studio/densepose.py`, which takes only the verified file
- `studio/download_mac.py`: without arguments, the 1.3B set, mask and DensePose files

Treat running these as a download.

## Updating a pin

Read the new revision's metadata, not its files, and show the user what changed. Update the manifest only on
approval. Results from different revisions are not comparable.

## Troubleshooting

| Symptom | Action |
|---|---|
| `SIZE` mismatch | Interrupted download. Run the same command again |
| `SHA-256` mismatch | Do not load the file. Move it aside and download it again after approval |
| Script cannot find weights | It expects `weights/MagicTryOn_14B_V1` relative to the working directory. A symlink works |
| Disk full | Weights belong on `/workspace`. Look for a second copy in the Hugging Face cache |

Only load `.pth`, `.pt` and `.pkl` files from the sources above. Pickle files can run code when loaded.

## Validation

- `check_weights.py` prints `OK`, with `--hash` after a download.
- `git status --short` lists no weight files.
- The experiment record names the repo and revision.

## References

- [License position](references/licenses.md)
- [Model management rules](../../rules/model-management.md)
