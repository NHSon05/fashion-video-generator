# Feature Specification: Three fashion try-on clips

**Feature Branch**: `001-fashion-tryon-clips`

**Created**: 2026-12-18

**Status**: Draft

**Input**: `docs/fashion-video-ai-plan.html`, v1.0. That file is not in git because it embeds footage of a person.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Baseline clip of one dressed model (Priority: P1)

Make a 3-second clip of one model, already wearing the right outfit, who follows a reference motion.

**Why this priority**: If motion is wrong here, try-on work cannot fix it.

**Independent Test**: Produce the clip from one dressed photo and motion clip 01, then score it.

**Acceptance Scenarios**:

1. **Given** motion clip 01, **When** its motion is extracted, **Then** there are 49 ordered poses of one person with continuous shoulders and hips.
2. **Given** motion clip 02, **When** it is checked, **Then** the wrist leaving the frame near 2.5 s is reported.
3. **Given** valid poses and a matching photo, **When** a 17-frame test succeeds and the 49-frame run follows, **Then** the clip opens and a person scores it on all five criteria.

---

### User Story 2 - Approved still for each dress (Priority: P2)

Make one still of the same model in each of three dresses: plain, one-shoulder and lace.

**Why this priority**: A wrong still always makes a wrong clip, and a still is cheaper to fix.

**Independent Test**: Compare each still with the real product photo, using three identifying details per dress.

**Acceptance Scenarios**:

1. **Given** the original model photo and a dress photo, **When** the still is made, **Then** color, length and the three details match and the face, hair and hands are unchanged.
2. **Given** a still with a wrong detail, **When** it is reviewed, **Then** it is rejected and corrected before any video is made.

---

### User Story 3 - One clip per dress (Priority: P3)

Turn each approved still into a clip with the same motion, framing and settings as the baseline.

**Why this priority**: This is the deliverable, but it depends on the first two stories.

**Independent Test**: Score each of the three clips separately.

**Acceptance Scenarios**:

1. **Given** an approved still and the baseline settings, **When** the clip is made, **Then** only the still differs from the baseline run.
2. **Given** two failed video attempts for a dress, **When** the round ends, **Then** the dress is recorded as not passed.

---

### User Story 4 - Comparison with a video-based method (Priority: P4)

Compare with a method that edits the source video, or record why the comparison was skipped.

**Why this priority**: Only useful if the story 3 clips drift, or must follow the source video closely.

**Independent Test**: The comparison file holds like-for-like scores and costs, or a reason for skipping.

**Acceptance Scenarios**:

1. **Given** clips that meet the need, or no suitable source video, **When** this story is reviewed, **Then** the reason for skipping is recorded and neither method is called better.

---

### User Story 5 - Decision on what comes next (Priority: P5)

Decide whether to continue, narrow the product types or change the motion method.

**Why this priority**: It needs the results of the other stories.

**Independent Test**: Every claim in the decision points to a run record.

**Acceptance Scenarios**:

1. **Given** the scored runs, **When** the decision is written, **Then** it states passes, repeated faults, time and cost per passing clip, and usage rights.

### Edge Cases

- A hand leaves the frame or crosses the garment.
- The photo does not match the first pose, or is landscape while the output is portrait.
- The garment mask is empty, or covers the face, hair or hands.
- A model file is missing, altered, or different from the one requested.
- The run never starts, runs out of memory, or ends without a readable video.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Each clip MUST have 49 frames at 16 fps and 288 × 512.
- **FR-002**: All A1 clips MUST share the baseline's motion, framing, seed, sampler and motion prompt.
- **FR-003**: Pose sequences MUST be checked for count, order, a single person and missing joints before video is made.
- **FR-004**: Images, poses and masks MUST be resized or cropped the same way, never stretched.
- **FR-005**: Every run MUST be recorded from the moment it starts, including runs that fail to start.
- **FR-006**: A record MUST show the requested model separately from the model actually loaded, and leave the latter blank if unknown.
- **FR-007**: Model files MUST be pinned and verified before loading.
- **FR-008**: A still MUST be approved by a person before its clip is made.
- **FR-009**: Each dress MUST have at most two video attempts in this round.
- **FR-010**: Downloads of weights, paid machines and uploads of private footage MUST be approved first.

### Key Entities

- **Motion**: a source clip and its ordered poses.
- **Dress**: product photo, three identifying details, approved still and final clip.
- **Run record**: inputs, settings, models, result, duration, memory, cost and scores of one run.

## Success Criteria *(mandatory)*

Each clip is scored on five points: correct garment, face and hair, motion, background, and stability. Review it at
normal and slow speed, and stop at frames 0, 12, 24, 36 and 48 and where a hand crosses the garment.

### Measurable Outcomes

- **SC-001**: The baseline clip scores 5/5.
- **SC-002**: All three dresses have a clip that scores 5/5. A lower count is a valid result but not a success.
- **SC-003**: 100% of inference runs have a record.
- **SC-004**: Cloud spending stays within the approved cap (300,000 đ proposed).
- **SC-005**: A recorded run can be repeated from committed files plus the listed inputs and weights.

## Assumptions

- This is a noncommercial experiment. Commercial use needs a separate rights review.
- The project owner supplies the photos, confirms consent and judges quality.
- Out of scope: frontend, backend, queue, login, editing, training and batch rendering.
