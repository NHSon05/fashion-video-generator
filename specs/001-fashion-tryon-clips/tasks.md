# Tasks: Three fashion try-on clips

**Input**: [spec.md](./spec.md), [plan.md](./plan.md)

**Tests**: included, because the source plan asks for them.

**Format**: `[ID] [P?] [Story?] Description`. **[P]** means it can run in parallel. **OWNER** means only you can do it.
**APPROVAL** means stop and ask first. "Step" numbers refer to the HTML plan.

## Phase 1: Setup (steps 00–01)

- [x] T001 Create the repo folders, `README.md` and `.gitignore`
- [x] T002 Install ComfyUI v0.49.2 beside the repo and pin it in `configs/mac.yaml` and `configs/comfyui-mac-requirements.txt`
- [x] T003 Record local paths in `configs/mac.local.yaml` and point ComfyUI's `extra_model_paths.yaml` at `models/`
- [x] T004 Install the DWPose node code (`comfyui_controlnet_aux`) without weights, pin its commit in `configs/mac.yaml`, refresh `configs/comfyui-mac-requirements.txt`, and note any CUDA-only requirement
- [x] T005 APPROVAL Commit the setup: `.gitignore`, `.claude/`, `.specify/`, `specs/` and `configs/`, after checking `git status` for private files

## Phase 2: Foundational (blocks every inference run)

- [x] T006 Write `scripts/checkpoints.py`, reading pins from `configs/models.yaml`, and fix the imports in `.claude/skills/workflow-reproduction/scripts/record_run.py` and `.claude/skills/model-weight-manager/scripts/check_weights.py`
- [x] T007 [P] Add `tests/test_checkpoints.py`: missing file, wrong SHA-256 and unpinned pickle are all refused
- [x] T008 Write `scripts/run_workflow.py`: start ComfyUI on localhost, submit one API-format workflow, wait, report errors with a nonzero exit code, and stop the server
- [x] T009 Add `tests/test_record_run.py` using fake data: a command that cannot start still leaves a record, `print(1)` leaves the loaded model blank, and a model file loaded by a child process is detected

**Checkpoint**: tests pass and both helper scripts show `--help` without errors.

## Phase 3: User Story 1 - Baseline clip A0 (P1) 🎯 MVP

**Goal**: one 49-frame clip of a dressed model. **Independent test**: the clip opens and has a score out of 5.

### Inputs (step 02)

- [ ] T010 [US1] Extract the two MP4s embedded in `docs/fashion-video-ai-plan.html` to `assets/motions/` and confirm 49 frames, 16 fps and 288 × 512
- [x] T011 [US1] OWNER Confirm that the people in the two clips are adults who agreed to try-on use, noted in `assets/SOURCES.md`
- [ ] T012 [US1] OWNER Put one full-body photo of the model in the correct outfit in `assets/persons/`, close to the first pose of clip 01, and confirm consent in `assets/SOURCES.md`
- [ ] T013 [US1] Crop or pad the photo to 288 × 512 without stretching, and compare its shoulders and hips with pose frame 0 (after T017)

### Motion (step 03)

- [ ] T014 [US1] APPROVAL Present DWPose weights (size, source, license, destination), then download, hash and pin them in `configs/models.yaml`
- [ ] T015 [P] [US1] Write `scripts/check_pose.py` and `tests/test_check_pose.py`: frame count and order, exactly one person, missing joints, and jumps in shoulders or hips
- [ ] T016 [US1] Build `workflows/pose/dwpose.json` with body and hands enabled, saving pose images and joint coordinates
- [ ] T017 [US1] Run clip 01 through the recorder to `outputs/pose-01/` and pass `check_pose.py` with 49 frames
- [ ] T018 [US1] Run clip 02 and confirm that `check_pose.py` warns about the wrist near 2.5 s

### Video (step 04)

- [ ] T019 [US1] APPROVAL Compare UMT5 FP8 and FP16, then present the Wan Fun Control 1.3B, text encoder, VAE and CLIP Vision files; after approval download to `models/wan2.1-comfyui-repackaged/`, hash and pin them
- [ ] T020 [US1] Build `workflows/animation/wan-control.json` from ComfyUI's `wan2.1_fun_control` template, feeding saved poses to `control_video` and the photo to `start_image` and CLIP Vision
- [ ] T021 [US1] Run 17 frames with poses 0–16 on the Mac through the recorder, saving to `outputs/A0/`
- [ ] T022 [US1] Review time and memory from T021 with the owner; if the Mac is unsuitable, go to the GPU task T044
- [ ] T023 [US1] Run all 49 frames with the same seed and settings
- [ ] T024 [US1] OWNER Score the clip on the five criteria; scores go in its `record.json`

**Checkpoint**: A0 must score 5/5 before Phase 4. If not, fix the first-pose match or use a gentler motion.

## Phase 4: User Story 2 - Three approved stills (P2, step 05)

**Goal**: one approved PNG per dress. **Independent test**: each still matches its product photo.

- [ ] T025 [US2] OWNER Add the original model photo to `assets/persons/` and three product photos to `assets/garments/`, with usage rights noted in `assets/SOURCES.md`
- [ ] T026 [US2] OWNER List three identifying details for each dress in `experiments/garments.md`
- [ ] T027 [US2] APPROVAL Choose a CatVTON node, check that it runs on MPS, and present its code and weights with the noncommercial license; then install, pin and add its path to ComfyUI's `extra_model_paths.yaml`
- [ ] T028 [US2] Draw masks in `assets/masks/` that cover the old clothes and the new dress area but not the hair, face or hands, and reject empty masks or masks that do not match the photo size
- [ ] T029 [US2] Build `workflows/image-tryon/catvton.json` and make the plain dress still in `outputs/stills/`
- [ ] T030 [US2] OWNER Approve or reject the plain dress still; fix the mask or input before continuing
- [ ] T031 [US2] Make the one-shoulder and lace stills, always starting from the original photo
- [ ] T032 [US2] OWNER Approve or reject both stills

**Checkpoint**: only approved stills move on. One approved dress is enough to start Phase 5.

## Phase 5: User Story 3 - Three dress clips A1 (P3, step 06)

**Goal**: one clip per dress. **Independent test**: each clip has its own score out of 5.

- [ ] T033 [US3] Run the plain dress through the unchanged A0 workflow, saving to `outputs/A1/`, and confirm from the records that only the still changed
- [ ] T034 [US3] Run the one-shoulder dress the same way
- [ ] T035 [US3] Run the lace dress the same way
- [ ] T036 [US3] OWNER Score all three clips; allow at most one more attempt per dress, changing one variable

**Checkpoint**: every dress has a result, passed or not.

## Phase 6: User Story 4 - MagicTryOn comparison (P4, step 07, optional)

**Goal**: a fair comparison or a reason to skip. **Independent test**: `experiments/comparison.md` contains one of them.

- [ ] T037 [US4] OWNER Decide whether A1 drift or close source matching justifies the comparison; if not, write the reason in `experiments/comparison.md` and skip T038–T039
- [ ] T038 [US4] APPROVAL Make a clean upstream checkout at `0ef4b17869d9cccc86c61f5b7ec656d365e0ae82` and present the 14B weights and GPU plan
- [ ] T039 [US4] Run the official baseline, then the matching person, dress and motion, and compare scores and costs in `experiments/comparison.md`

## Phase 7: User Story 5 - Decision (P5, step 08)

**Goal**: an evidence-based next step. **Independent test**: each claim cites a run record.

- [ ] T040 [US5] Summarize passes, repeated faults, time and cost per passing clip in `experiments/decision.md`
- [ ] T041 [US5] Review usage rights for people, images, code and weights in `experiments/decision.md`
- [ ] T042 [US5] OWNER Choose to continue, narrow the product types or change the motion method
- [ ] T043 [US5] Add the working setup and rerun commands to `README.md`, then repeat one recorded run from them

## Only if needed: rented GPU

- [ ] T044 APPROVAL Write `configs/gpu.yaml`, get a live price, and agree the GPU, time, maximum spend, stop time and footage upload; then check that the recorder sees ComfyUI's CUDA-only safetensors loader; run 17 frames before 49, download the results, remove the footage, stop the machine and report the cost

## Dependencies

- Phase 2 blocks all inference. T007 and T009 follow T006; T009 also needs T008.
- US1 → US2 → US3 → US4 → US5. US2 waits for A0 to pass, so CatVTON work is not wasted on broken motion.
- In US1, T013 and T018 follow T017, and T017 needs T011 and T014–T016.

## Parallel work

- T007 and T008 can run together after T006.
- T015 needs no weights, so it can be written while T014 waits for approval.
- The owner can collect photos (T012, T025) and details (T026) at any time.
- Run one inference job at a time on the Mac.

## Implementation strategy

The MVP is Phases 1–3: one scored A0 clip. Stop there and review before any CatVTON work.
