#!/usr/bin/env python3
"""Fetch only the data listed in the pinned manifest. No Omarchy code is run."""
import argparse
import concurrent.futures
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import tempfile
from urllib.parse import quote


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--source", type=Path, help="offline working tree at the pinned revision")
    cli.add_argument("--out", type=Path, default=Path("omarchy-assets.tar"))
    args = cli.parse_args()
    manifest = json.loads(Path(__file__).with_name("manifest.json").read_text())
    base = "https://raw.githubusercontent.com/basecamp/omarchy/" + manifest["revision"] + "/"

    def fetch(name):
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(name)
        if args.source:
            body = (args.source / name).read_bytes()
        else:
            body = subprocess.check_output([
                "curl", "-fsSL", "--proto", "=https", "--max-time", "60",
                "--retry", "3", "--max-filesize", "33554432", base + quote(name)
            ])
        if hashlib.sha256(body).hexdigest() != manifest["files"][name]:
            raise ValueError(f"SHA-256 mismatch: {name}")
        return name, body

    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        out = Path(tmp) / "assets.tar"
        with tarfile.open(out, "w") as archive, concurrent.futures.ThreadPoolExecutor(6) as pool:
            for name, body in pool.map(fetch, sorted(manifest["files"])):
                info = tarfile.TarInfo(name)
                info.size = len(body)
                archive.addfile(info, io.BytesIO(body))
        out.replace(args.out)
    print(len(manifest["files"]), "verified files in", args.out)


if __name__ == "__main__":
    main()
