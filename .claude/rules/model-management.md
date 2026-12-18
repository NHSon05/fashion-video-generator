# Model management

- Never start a weight download without approval. State size, destination, free space and license first. Some
  scripts download on first use; the `model-weight-manager` skill lists them.
- Pin every model to a revision in `configs/models.yaml`.
- Verify SHA-256 after a download and before loading. Never load an unpinned pickle file.
- Store weights in `models/<name>/`. Do not rename, convert or overwrite official files.
- Wan 2.1 Fun Control 1.3B is the main video model and CatVTON makes the stills. MagicTryOn is only for step 07:
  14B is its baseline, its 1.3B is for Mac smoke tests, and Turbo is out until upstream provides the missing parts.
- The CatVTON and MagicTryOn code and weights are noncommercial. Say so whenever an output may be used for business.
