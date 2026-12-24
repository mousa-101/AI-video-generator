# Repository checks

From the project root, run `python scripts/verify_phase1.py` with Python 3.10 or newer and Git on PATH. The check reads the Git index, validates the initial document set and local references, and exercises exclusion rules without creating secret files. A nonzero exit indicates a failed check. The check does not install or authenticate anything.

Phase 5 will own packaging and model transfer validation. Phase 6 will own approved diagram rendering and report export. No build or media tools run during the repository check.
