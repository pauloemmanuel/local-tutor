"""Download the models that are missing. After this, everything runs offline."""

import os
from pathlib import Path

os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from huggingface_hub import model_info, snapshot_download

import models

REPOS = models.repos(models.current, models.TEACHERS)
DONE = ".complete"  # written inside a snapshot when all of it arrived: an interrupted download also leaves a snapshot


def _cached(repo):
    try:
        return Path(snapshot_download(repo, local_files_only=True))
    except Exception:
        return None


def complete(repo):
    before = _cached(repo)
    return bool(before and (before / DONE).exists())


def ensure(repo):
    before = _cached(repo)
    if complete(repo):
        return
    print(f"Checking {repo} and downloading what is missing...", flush=True)
    try:
        model_info(repo, timeout=10)  # without internet, snapshot_download returns an incomplete snapshot and says nothing
        (Path(snapshot_download(repo)) / DONE).touch()
    except Exception as error:
        if not before:
            raise
        print(f"Warning: I could not check {repo} ({type(error).__name__}). I will use the copy on this Mac. "
              "If a model does not load, start again with internet.", flush=True)


if __name__ == "__main__":
    print(models.summary(), flush=True)
    for name in REPOS:
        ensure(name)
