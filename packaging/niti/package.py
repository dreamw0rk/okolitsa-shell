#!/usr/bin/env python3
"""Build unsigned inputs for a Forgejo release consumed by NitiPluginReg."""
import argparse
import base64
from pathlib import Path
import gzip
import hashlib
import io
import json
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
NAME = "okolitsa-shell"
VERSION = "6.2.0"
ARCH = {"aarch64": 183, "x86_64": 62}
DATA = (
    "manage.py", "okolitsa_i18n.py", "desktop_commands.py", "focus_timer.py", "okolitsa-shell", "okolitsa-shell.scss", "applications.py", "menu.py",
    "desktop.py", "icons.py", "symbolic.json", "settings.css", "surface.css",
    "okolitsa-gtk.path", "okolitsa-gtk.service",
    "LICENSES/Gtk4LayerShell-LICENSE", "LICENSES/Niti-LICENSE",
    "LICENSES/NiriSettings-LICENSE",
)
NATIVE = (
    "libokolitsa-menu.so", "libniti-launcher-1.0.so.0",
    "libniti-applications-1.0.so.0", "niri-settings",
)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def publisher():
    key = (HERE / "okolitsa-shell.pub").read_text().splitlines()[1]
    raw = base64.b64decode(key, validate=True)
    if len(raw) != 42 or raw[:2] != b"Ed":
        raise ValueError("Expected a Minisign Ed25519 public key")
    return dict(id="mindw0rk", name="mindw0rk · Околица",
                key_id=raw[2:10][::-1].hex().upper(),
                fingerprint="SHA256:" + digest(raw), public_key=key)


def package(arch, folder, out):
    def native(name):
        data = (folder / name).read_bytes()
        if data[:6] != b"\x7fELF\x02\x01" or int.from_bytes(data[18:20], "little") != ARCH[arch]:
            raise ValueError(f"{name} is not a {arch} binary")
        return data

    platform = f"{arch}-linux-gnu"
    path = out / f"{NAME}-{VERSION}-{platform}.tar.gz"
    lib = f"lib{NAME}.so"
    files = {lib: native(lib), "panel.py": (HERE/"panel.py").read_bytes()}
    files[f"{NAME}.plugin"] = (
        f"[Plugin]\nModule={NAME}\nName=Околица\nVersion={VERSION}\n"
        "Authors=mindw0rk\nDescription=Оформление и командное меню для Niti\n"
        "Icon=preferences-system-symbolic\nWebsite=https://github.com/dreamw0rk/okolitsa-shell\n"
    ).encode()
    files[f"{NAME}.manifest"] = (
        f"[Plugin]\nModule={NAME}\nSHA256={digest(files[lib])}\n"
    ).encode()
    files.update({f"profile/{Path(name).name}": (ROOT/name).read_bytes() for name in DATA})
    files.update({f"profile/{name}": native(name) for name in NATIVE})
    typename = "Gtk4LayerShell-1.0.typelib"
    files[f"profile/{typename}"] = (folder / typename).read_bytes()
    files["SOURCES.md"] = (HERE / "SOURCES.md").read_bytes()
    for name in ("LICENSE", "NOTICE"):
        files[name] = (ROOT / name).read_bytes()
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz, \
            tarfile.open(fileobj=gz, mode="w|", format=tarfile.USTAR_FORMAT) as tar:
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.mode = 0o755 if name in ("profile/okolitsa-shell", "profile/menu.py", "profile/niri-settings") else 0o644
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return dict(platform=platform, kind="tar.gz", path=path.name, size=path.stat().st_size,
                sha256=digest(path.read_bytes()), signature=path.name + ".minisig")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("binaries", type=Path, help="Directory with aarch64 and x86_64 subdirectories")
    cli.add_argument("dest", type=Path, help="New or empty output directory")
    a = cli.parse_args()
    a.dest.mkdir(parents=True, exist_ok=True)
    if any(a.dest.iterdir()):
        cli.error("Use an empty output directory to avoid stale files or signatures")
    artifacts = [package(arch, a.binaries / arch, a.dest) for arch in ARCH]
    manifest = dict(schema=1, id=NAME, name="Околица", version=VERSION, type="widget",
                    min_niti="0.1.0", panel_api=1,
                    permissions=["files.read","files.write","dbus.session","exec"],
                    artifacts=artifacts, publisher=publisher())
    (a.dest/"plugin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n")
    print(manifest["publisher"]["fingerprint"])
    for item in artifacts:
        print(item["path"], item["size"], item["sha256"])


if __name__ == "__main__":
    main()
