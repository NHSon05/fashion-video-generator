# Fashion Video AI Constitution

The detailed rules are in `.claude/rules/`. This file states the principles and does not replace them.

## Core Principles

### I. Reproducible experiments
Every inference run leaves a `record.json`, including failed runs. Change one variable per experiment and compare it
with a recorded baseline. Never edit measured values. See `.claude/rules/experiment-reproducibility.md`.

### II. Pinned and verified models
Every model has a pinned revision and SHA-256 in `configs/models.yaml`, checked before loading. No weight download
starts without approval of its size, source, destination and license. See `.claude/rules/model-management.md`.

### III. Mac first, paid GPU by approval
Do preparation, checks and first attempts on the Mac. Each paid GPU action needs explicit approval with a price,
maximum spend and stop time. See `.claude/rules/gpu-cost-control.md`.

### IV. Consent and privacy
Use only footage of adults who agreed to clothing try-on. Footage, photos, weights, outputs and secrets stay out of
git. See `.claude/rules/security.md`.

### V. A person judges quality
A run that exits cleanly is not a pass. A person scores every final clip against the five criteria in the spec.

### VI. Smallest change that works
No frontend, backend, queue, training or batch rendering before the pipeline gives repeatable results.

## Governance

If this file and `.claude/rules/` disagree, the rules win and this file is corrected. Amendments need the project
owner's approval and a version bump.

**Version**: 1.0.0 | **Ratified**: 2026-12-18 | **Last Amended**: 2026-12-18
