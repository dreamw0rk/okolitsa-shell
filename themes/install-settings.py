#!/usr/bin/env python3
"""User-scoped Niti Settings build. Keep packaged launchers and executable intact."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

home = Path.home()
app = "org.plafon.NitiSettings"
base = home / ".local/share/okolitsa-themes"
binary = base / "bin/niri-settings"
launchers = [
    (Path("/usr/share/applications"), home / ".local/share/applications", app + ".desktop"),
    (Path("/etc/xdg/autostart"), home / ".config/autostart", app + ".autostart.desktop"),
]
mark = "# Managed by okolitsa-themes\n"


def require_arch(header, name):
    """ELFCLASS64, little endian, native e_machine."""
    machine = os.uname().machine
    expected = {"aarch64": 183, "x86_64": 62}.get(machine)
    if (not expected or len(header) < 20 or header[:6] != b"\x7fELF\x02\x01"
            or int.from_bytes(header[18:20], "little") != expected):
        raise SystemExit(f"Файл {name} не подходит для {machine}. Проверьте архитектуру архива.")


def main():
    if os.getuid() == 0 or len(sys.argv) != 2:
        sys.exit("Run in the desktop account: install-settings.py ./niri-settings | --stock")
    os.umask(0o077)
    files = {}
    for directory, target, name in launchers:
        destination = target / name
        if destination.is_symlink() or (destination.exists() and not destination.read_text().startswith(mark)):
            sys.exit(f"Custom launcher already exists: {destination}")
        if sys.argv[1] == "--stock":
            # Removing our launchers must also work after a system upgrade or removal.
            files[destination] = None
            continue
        contents = (directory / name).read_text()
        if "Exec=niri-settings" not in contents:
            sys.exit(f"Unknown launcher: {name}")
        files[destination] = mark + contents.replace("Exec=niri-settings", f'Exec="{binary}"')
    if sys.argv[1] == "--stock":
        for dst in files:
            dst.unlink(missing_ok=True)
        return
    src = Path(sys.argv[1])
    with src.open("rb") as stream:
        require_arch(stream.read(20), src)
    catalog = json.loads((base / "catalog.json").read_text())
    pictures = base / "previews"
    pictures.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as temp:
        temp = Path(temp)
        for key, info in catalog.items():
            if not key.isascii() or not key.replace("-", "").isalnum():
                sys.exit(f"Invalid theme identifier: {key}")
            photo = Path(info["backup"] if "backup" in info else info["wallpapers"][0])
            name = key + ".png"
            subprocess.run(["gdk-pixbuf-thumbnailer", "-s", "320", photo.as_uri(), temp/name],
                           check=True, timeout=30)
            (temp / name).replace(pictures / name)
        binary.parent.mkdir(exist_ok=True)
        if src.resolve() != binary.resolve():
            shutil.copyfile(src, temp / "niri-settings")
            (temp / "niri-settings").chmod(0o700)
            (temp / "niri-settings").replace(binary)
    for dst, contents in files.items():
        dst.parent.mkdir(exist_ok=True, parents=True)
        dst.write_text(contents)
    print(f"{len(catalog)} previews. Niti Settings SHA256 {hashlib.sha256(binary.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
