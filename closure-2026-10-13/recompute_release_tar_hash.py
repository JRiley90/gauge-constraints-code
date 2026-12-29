#!/usr/bin/env python3
"""Read-only reproduction of the repository's deterministic source-tar hash.

This deliberately does not import or execute src/generate_hashes.py and does not
write SHA256SUMS, release_info.tex, Git refs, or any repository files.
"""
from pathlib import Path
import hashlib, io, os, sys, tarfile

EXCLUDE_DIRS = {".git", "manuscript", "__pycache__"}
EXCLUDE_FILES = {"SHA256SUMS", "release_info.tex"}

def deterministic_tar_sha256(root: Path) -> tuple[str, int]:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for dp, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
            for name in sorted(files):
                if name in EXCLUDE_FILES or name.endswith(".pyc"):
                    continue
                path = Path(dp) / name
                info = tar.gettarinfo(str(path), path.relative_to(root).as_posix())
                info.mtime = 0
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                info.mode = 0o644
                with path.open("rb") as f:
                    tar.addfile(info, f)
    payload = buf.getvalue()
    return hashlib.sha256(payload).hexdigest(), len(payload)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: recompute_release_tar_hash.py PATH_TO_CLEAN_TAG_TREE")
    root = Path(sys.argv[1]).resolve()
    digest, size = deterministic_tar_sha256(root)
    print(f"root={root}")
    print(f"deterministic_tar_bytes={size}")
    print(f"deterministic_tar_sha256={digest}")
