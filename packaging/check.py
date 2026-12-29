#!/usr/bin/env python3
"""Offline repository checks and optional verification of a signed Niti release."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import tarfile
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
NITI = ROOT / "packaging/niti"
PKG = runpy.run_path(str(NITI / "package.py"))
KEY = NITI / "okolitsa-shell.pub"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_checks():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    files = [ROOT / name.decode() for name in tracked.split(b"\0") if name]
    for path in files:
        if path.suffix == ".py" or path.name in ("okolitsa-shell", "okolitsa-theme"):
            ast.parse(path.read_text(), filename=str(path))
        elif path.suffix == ".sh":
            subprocess.run(["bash", "-n", path], check=True)
        elif path.suffix == ".json":
            json.loads(path.read_text())
        elif path.suffix == ".svg":
            ElementTree.parse(path)
        elif path.suffix == ".md":
            links = re.findall(r'\]\(([^ )]+)\)|(?:src|href)="([^"]+)"', path.read_text())
            for md, html in links:
                link = urlsplit(md or html)
                if link.scheme or link.netloc or not link.path:
                    continue
                dest = (path.parent / unquote(link.path)).resolve()
                require(dest.is_relative_to(ROOT) and dest.exists(), f"{path.name}: {dest}")
    require("niri-settings" not in PKG["NATIVE"], "Bundled Settings executable")
    for name in PKG["DATA"]:
        require((ROOT / name).is_file(), f"Missing package input: {name}")
    require(not any(n.startswith("libniti-") for n in PKG["NATIVE"]), "Bundled Niti override")
    icons = runpy.run_path(str(ROOT / "icons.py"))
    masks = json.loads((ROOT / "symbolic.json").read_text())
    for shape, shade in icons["APPS"].values():
        require(shade in icons["PALETTE"], shade)
        ElementTree.fromstring(icons["svg"](shape, *icons["PALETTE"][shade][:2]))
    for shape in icons["SYMBOLS"].values():
        require(masks.get(shape), f"Missing icon: {shape}")
    themes = json.loads((ROOT / "themes/manifest.json").read_text())["files"]
    for name, digest in themes.items():
        require(not Path(name).is_absolute() and ".." not in Path(name).parts, name)
        require(re.fullmatch(r"[0-9a-f]{64}", digest), name)
    fingerprint = PKG["publisher"]()["fingerprint"]
    for name in ["README.md", "docs/quickstart.en.md", "packaging/niti/README.md"]:
        require(fingerprint in (ROOT / name).read_text(), f"Wrong publisher fingerprint in {name}")
    print(f"OK source files, local links, {len(icons['APPS'])} app icons, "
          f"{len(icons['SYMBOLS'])} symbols, {len(themes)} theme files and publisher key")


def verify(directory):
    def signed(path):
        subprocess.run(["minisign", "-V", "-q", "-p", KEY, "-m", path,
                        "-x", str(path) + ".minisig"], check=True)

    manifest = directory / "plugin.json"
    signed(manifest)
    doc = json.loads(manifest.read_bytes())
    require(doc["publisher"] == PKG["publisher"](), "Unexpected publisher")
    require(doc["schema"] == doc["panel_api"] == 1 and doc["type"] == "widget", "Wrong API")
    require(doc["id"] == PKG["NAME"] and doc["version"] in ("6.2.0", PKG["VERSION"]), "Wrong release")
    arches = {arch + "-linux-gnu": machine for arch, machine in PKG["ARCH"].items()}
    require(len(doc["artifacts"]) == len(arches), "Unexpected number of archives")
    for entry in doc["artifacts"]:
        platform = entry["platform"]
        machine = arches.pop(platform)
        filename = f"{doc['id']}-{doc['version']}-{platform}.tar.gz"
        require(entry["path"] == filename and entry["signature"] == filename + ".minisig", filename)
        archive = directory / filename
        require(archive.stat().st_size == entry["size"] and sha(archive) == entry["sha256"], filename)
        signed(archive)
        with tarfile.open(archive) as tar:
            members = tar.getmembers()
            names = set(tar.getnames())
            require(len(names) == len(members), "Duplicate paths")
            for item in members:
                require(item.isfile() and not item.mode & 0o6022 and not Path(item.name).is_absolute()
                        and ".." not in Path(item.name).parts, item.name)
            for name in ["panel.py", "okolitsa-shell.plugin", "profile/manage.py", "profile/menu.py"]:
                require(name in names, name)
            binaries = ["libokolitsa-shell.so", *("profile/"+n for n in PKG["NATIVE"])]
            # The published 6.2.0 archives predate the separation. Still verify both ELF files.
            if doc["version"] == "6.2.0":
                binaries.append("profile/libokolitsa-menu.so")
            else:
                require({n for n in names if ".so" in Path(n).suffixes} == {"libokolitsa-shell.so"},
                        "Expected one native widget in the package")
            overrides = {n for n in names if Path(n).name.startswith("libniti-")}
            if doc["version"] == "6.2.0" and overrides:
                binaries.extend(["profile/libniti-launcher-1.0.so.0", "profile/libniti-applications-1.0.so.0"])
            if "profile/niri-settings" in names:
                require(doc["version"] == "6.2.0" and "profile/stock_settings.py" not in names,
                        "Unexpected Settings executable")
                binaries.append("profile/niri-settings")
            require(overrides.issubset(binaries), "Bundled Niti override")
            for name in binaries:
                binary = tar.extractfile(name).read()
                require(binary[:6] == b"\x7fELF\x02\x01" and
                        int.from_bytes(binary[18:20], "little") == machine, name)
                if name == "libokolitsa-shell.so":
                    digest = hashlib.sha256(binary).hexdigest()
                    meta = tar.extractfile("okolitsa-shell.manifest").read().decode()
                    require("SHA256="+digest in meta.splitlines(), "Widget checksum mismatch")
        print(f"OK signature, metadata and binaries for {platform}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--release", type=Path, help="Directory with the six signed release files")
    args = cli.parse_args()
    source_checks()
    if args.release:
        verify(args.release)
