"""Publish the web console as a Hugging Face Space (Docker SDK, the repository's Dockerfile).

    pip install huggingface_hub
    HF_TOKEN=hf_... python deploy/hf_space.py <user>/<space-name> [--private]

Uploads the committed state of the repository (git archive HEAD), without what the image does not use (.dockerignore:
the raw rtp/position caches, results, reports, legacy code), and with the Space card (deploy/space_card.md) put in
front of README.md. The Space then builds the image and serves it at https://<user>-<space-name>.hf.space.
Re-running it updates the Space to the current commit (files removed from the repository are removed there too).
"""
import argparse
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = ("data/rtp/", "data/position/", "results/", "report/", "docs/", "legacy/", "analysis/", "tools/")


def stage(dest):
    tar = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=ROOT, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        members = [m for m in t.getmembers() if not (m.name + "/").startswith(SKIP)]
        t.extractall(dest, members=members, filter="data")
    card = (ROOT / "deploy" / "space_card.md").read_text()
    readme = dest / "README.md"
    readme.write_text(card.rstrip() + "\n\n" + readme.read_text())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("space", help="<user or org>/<space name>")
    ap.add_argument("--private", action="store_true", help="create the Space private (default: public)")
    a = ap.parse_args()
    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("set HF_TOKEN to a Hugging Face token with write access")
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, capture_output=True,
                           text=True).stdout.strip()
    if dirty:
        print("note: uncommitted changes are NOT uploaded (the Space gets HEAD)", file=sys.stderr)
    from huggingface_hub import HfApi
    api = HfApi(token=token)
    api.create_repo(a.space, repo_type="space", space_sdk="docker", private=a.private, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="golem-space-"))
    try:
        stage(tmp)
        api.upload_folder(folder_path=str(tmp), repo_id=a.space, repo_type="space", delete_patterns="*",
                          commit_message="Update from " + subprocess.run(
                              ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True).stdout.strip())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    owner, name = a.space.split("/")
    print(f"Space: https://huggingface.co/spaces/{a.space}")
    print(f"App (once the build finishes, a few minutes): https://{owner}-{name}.hf.space".replace("_", "-").lower())


if __name__ == "__main__":
    main()
