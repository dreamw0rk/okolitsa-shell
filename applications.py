"""Discover optional Takt actions and fixed shortcuts without building an app index."""
from pathlib import Path
import os
import shutil
from gi.repository import GioUnix

NATIVE = Path.home()/".local/bin/takt"
FLATPAK_ID = "io.github.dreamw0rk.Takt"


def takt_entry(native):
    # Some PyGObject versions raise TypeError for a NULL desktop constructor.
    try:
        if native:
            desktop = Path.home()/".local/share/applications/org.okolitsa.Takt.desktop"
            return GioUnix.DesktopAppInfo.new_from_filename(str(desktop)) if desktop.is_file() else None
        return GioUnix.DesktopAppInfo.new(FLATPAK_ID + ".desktop")
    except TypeError:
        return None


def takt_command():
    """Prefer a working native launcher. Do not grant Flatpak any host permissions."""
    if NATIVE.is_file() and os.access(NATIVE, os.X_OK):
        return (str(NATIVE),)
    runner = shutil.which("flatpak")
    if runner and takt_entry(False):
        return (runner, "run", FLATPAK_ID)
    return ()


def shortcut(desktop_id):
    try:
        entry = GioUnix.DesktopAppInfo.new(desktop_id)
        return entry if entry and entry.should_show() else None
    except TypeError:
        return None
