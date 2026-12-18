---
name: video-preprocessing
description: Produces and checks MagicTryOn inputs from a person video and a garment image - frames, agnostic mask, agnostic video, DensePose, garment line map and caption. Use when preparing a custom video or garment, when masks or poses look wrong, or before any GPU run to confirm the inputs line up.
---

# Video preprocessing

## When to use

Use before any custom render, and whenever an output problem may come from the inputs.
The repo's own ViViD samples are already preprocessed. Check them, do not regenerate them.

## Responsibilities

- Produce four streams with the same size, fps and frame count, plus a garment image, line map and caption.
- Keep the original file untouched.
- Accept only footage of consenting adults. See the [security rules](../../rules/security.md).

## Choosing footage

One person, good light, clothing area visible from the first frame, no cuts and no fade-in.
The customize script reads up to 130 frames. The garment photo should be frontal on a plain background.

## Workflow

Run from the repo root. `ID` is a five-digit folder such as `00002`.
Several scripts have `00001` hardcoded at the bottom, so edit a copy or use that folder.

| Step | Command | Output |
|---|---|---|
| 1. Frames | `python inference/customize/video2image.py` | `images/0000.png` ... |
| 2. Mask | `python inference/customize/gen_mask/app_mask.py --folder datasets/person/customize/video/ID --category upper_body` | `mask/0000_mask.png` ... |
| 3. Agnostic | `python inference/customize/get_masked_person.py` | `agnostic/` |
| 4. DensePose | `bash inference/customize/detectron2/projects/DensePose/run.sh` | `image-densepose/` |
| 5. Line map | `python infer.py --dir_in <abs> --dir_out <abs> --mode detail --binarize -1 --fp16 True --device cuda:0`, from `inference/customize/AniLines` | line image |
| 6. Caption | `python inference/customize/get_garment_caption.py` | `vivo_caption_qwen.json` |
| 7. Videos | `python inference/customize/image2video.py` | `video`, `mask`, `agnostic`, `densepose` `.mp4` |

- The category is `upper_body`, `lower_body` or `dresses`. The flags exist only in this repo. Upstream hardcodes
  the folder and `upper_body`.
- `run.sh` sets its folder in `FOLDER_IDS` and calls `studio/densepose.py --folder <folder>`, which stops with the frame
  numbers if any frame has no person. Frames are never skipped or filled in.
- The mask step keeps proportions: wide frames are cropped around the person, tall ones padded. Frames longer than
  2.5 times their short side are rejected.
- Steps 1 and 7 use OpenCV, which applies rotation but ignores non-square pixels. Re-encode such a clip first.
- Step 7 overwrites `video.mp4` at a fixed 30 fps. **Keep a copy of the original first.** If the source is not
  30 fps, edit `fps` in a copy of the script.
- Review the caption by hand. It goes straight into the prompt.

## Weights

| Step | Needs | Location |
|---|---|---|
| Mask | `parsing_atr.onnx`, `parsing_lip.onnx`, `body_pose_model.pth` (README link) | `inference/customize/gen_mask/ckpt/` |
| DensePose | `model_final_162be9.pkl`, verified before each load | `inference/customize/gen_mask/ckpt/densepose/` |
| Line map | `detail.pth` (README link) | `inference/customize/AniLines/weights/` |
| Caption | `Qwen/Qwen2.5-VL-7B-Instruct`, **downloaded automatically on first use** | Hugging Face cache |

Ask before any step that triggers a download. OpenPose is licensed for noncommercial research only.

## Platforms

| Step | macOS ARM64 (`.venv-mac`) | Linux CUDA |
|---|---|---|
| Mask | works on CPU | works; parsing runs on CPU anyway |
| DensePose | works on CPU | default |
| Line map | untested; the weights are not installed | default |
| Caption | no, the script calls `.to("cuda")` | default |

On this Mac, mask and pose for 9 frames took about 30 to 55 seconds. Doing them here saves GPU time.

## Validation

```bash
python .claude/skills/video-preprocessing/scripts/check_inputs.py video.mp4 agnostic.mp4 mask.mp4 densepose.mp4
```

Add `--min-frames 85 --frames 20:85` for the ViViD scripts, which use only those frames. `1233058_detail.mp4` fails
without it: its first frame is a fade-in with no pose. Fix every `FAIL`. Read each `note`: the repo's own samples
trigger some, so a note means look, not reject. Then view first, middle and last frames and confirm that:

- the mask covers the whole old garment and spares face, hands and the other clothes
- the pose follows the body
- the line map shows seams and prints

## Troubleshooting

| Symptom | Action |
|---|---|
| `invalid_input` or `invalid_pose` with frame numbers | Nobody found there. `frames` counts from 0, the message from 1. Trim the clip or choose another |
| Empty mask | Wrong category, or the garment is out of view |
| Mask flickers | Occlusion, hair or fast turns. Choose a calmer clip before editing masks |
| Frame counts differ | Remove stale PNGs from the output folders and regenerate |
| `Mask not found` | `get_masked_person.py` expects `<frame>_mask.png` |

## References

- README section "Customize TryOn"
- `inference/customize/`, `studio/worker.py` (working example of steps 2 and 4)
- https://github.com/zhenglinpan/AniLines-Anime-Lineart-Extractor
