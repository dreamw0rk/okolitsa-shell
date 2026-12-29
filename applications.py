"""Shared per-user desktop application catalogue and native Niti pins."""
from pathlib import Path
import json
import os
import shutil
import re
import subprocess
from gi.repository import Gio, GioUnix
from okolitsa_i18n import tr

PINS=Path.home()/".config/niti/launcher-pinned.json"
TITLES={
    "org.gnome.DiskUtility.desktop":"Диски GNOME",
    "org.plafon.Diski.desktop":"Диски Niti",
    "org.plafon.NitiSettings.desktop":"Настройки",
    "kitty.desktop":"Терминал kitty",
}
NATIVE = Path.home()/".local/bin/takt"
FLATPAK_ID = "io.github.dreamw0rk.Takt"
LAUNCHERS = {"org.okolitsa.Takt.desktop", FLATPAK_ID + ".desktop"}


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


def supports_pocket(native):
    # Discover Takt's optional action without starting the launcher or patching Niti.
    info = takt_entry(native)
    return bool(info and "Pocket" in info.list_actions())


def title(app):
    return tr(TITLES[app.get_id()]) if app.get_id() in TITLES else app.get_display_name()


def key(app):
    return app.get_id().removesuffix(".desktop")


def pinned():
    try:
        items=json.loads(PINS.read_text())
    except (OSError,ValueError):
        return []
    if not isinstance(items,list):
        return []
    return list(dict.fromkeys(x.removesuffix(".desktop") for x in items if isinstance(x,str) and x))


def set_pin(app,enabled):
    # Let Niti enforce the limit and update its dock and persistent store.
    op="pin" if enabled else "unpin"
    result=subprocess.run(["niti-appgrid",op,key(app)],capture_output=True,
                          check=True,text=True,timeout=4)
    if result.stdout.strip()!="OK":
        raise ValueError(tr("Достигнут предел избранного") if "limit" in result.stdout else tr("Не удалось изменить избранное"))
    return pinned()


def identity(app):
    # Never group applications just because their translated names coincide.
    command=(app.get_commandline() or "").strip()
    if not command:return ("id", app.get_id())
    terminal=app.get_boolean("Terminal") if hasattr(app,"get_boolean") else False
    path=app.get_string("Path") if hasattr(app,"get_string") else ""
    return (app.get_display_name().strip().casefold(),command,terminal,path or "")


def catalogue():
    chosen=pinned()
    order={value:i for i,value in enumerate(chosen)}
    apps=[a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id() and a.get_id() not in LAUNCHERS]
    seen_ids=set()
    seen_commands=set()
    result=[]
    for app in sorted(apps,key=lambda x:(order.get(key(x),len(order)),title(x).casefold(),key(x))):
        signature=identity(app)
        if key(app) in seen_ids or signature in seen_commands:continue
        seen_ids.add(key(app))
        seen_commands.add(signature)
        result.append(app)
    return result


def matches(app,text):
    terms=(text.casefold().replace("ё","е")).split()
    variants=[title(app),app.get_display_name(),app.get_name(),key(app),
              app.get_executable() or "",app.get_generic_name() or ""]
    hay=" ".join(variants).casefold().replace("ё","е")
    layout=str.maketrans("qwertyuiop[]asdfghjkl;'zxcvbnm,.","йцукенгшщзхъфывапролджэячсмитьбю")
    back={v:k for k,v in layout.items()}
    return all(any(word.translate(mapping) in hay for mapping in ({},layout,back)) for word in terms)
