"""Retire the managed 6.x Settings launchers without touching the system or themes."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import tempfile

HOME = Path.home()
PROGRAM = HOME / ".local/share/okolitsa-themes/bin/niri-settings"
BACKUPS = HOME / ".local/state/okolitsa-shell/legacy-settings"
ENTRIES = (
    HOME / ".local/share/applications/org.plafon.NitiSettings.desktop",
    HOME / ".config/autostart/org.plafon.NitiSettings.autostart.desktop",
)
MARK = b"# Managed by okolitsa-themes\n"


def owned_entries():
    """Only claim a marked launcher whose target still matches our generated Exec."""
    for entry in ENTRIES:
        if entry.is_symlink() or not entry.is_file():
            continue
        data = entry.read_bytes()
        command = f'Exec="{PROGRAM}"'.encode()
        targets = [line for line in data.splitlines() if line.startswith(b"Exec=")]
        if data.startswith(MARK) and targets in ([command], [command + b" --background"]):
            yield entry, data


@contextmanager
def use_stock(previous_digest=None):
    """Retain backups across uninstall. Restore moved files if a profile update fails."""
    sources = dict(owned_entries())
    # A separately installed gallery or a locally edited executable is not ours.
    if (previous_digest and PROGRAM.is_file() and not PROGRAM.is_symlink()
            and all(p in sources or not os.path.lexists(p) for p in ENTRIES)):
        body = PROGRAM.read_bytes()
        if hashlib.sha256(body).hexdigest() == previous_digest:
            sources[PROGRAM] = body
    moved = {}
    try:
        if sources:
            BACKUPS.mkdir(mode=0o700, parents=True, exist_ok=True)
            if BACKUPS.is_symlink():
                raise OSError(f"Unexpected symlink: {BACKUPS}")
            dest = Path(tempfile.mkdtemp(prefix="profile-", dir=BACKUPS))
            for path, original in sources.items():
                if path.is_symlink() or path.read_bytes() != original:
                    raise OSError(f"Settings file changed: {path}")
                saved = dest / path.name
                path.rename(saved)
                moved[path] = saved
        yield tuple(moved)
    except BaseException:
        for path, saved in reversed(moved.items()):
            if not os.path.lexists(path):
                saved.rename(path)
        raise
