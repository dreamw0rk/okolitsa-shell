"""Shared per-user desktop application catalogue and native Niti pins."""
from pathlib import Path
import json
import re
import subprocess
from gi.repository import Gio

PINS=Path.home()/".config/niti/launcher-pinned.json"
TITLES={
    "org.gnome.DiskUtility.desktop":"Диски GNOME",
    "org.plafon.Diski.desktop":"Диски Niti",
    "org.plafon.NitiSettings.desktop":"Настройки",
    "kitty.desktop":"Терминал kitty",
}
LAUNCHER="org.okolitsa.Takt.desktop"


def title(app):
    return TITLES.get(app.get_id(),app.get_display_name())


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
        raise ValueError("Достигнут предел избранного" if "limit" in result.stdout else "Не удалось изменить избранное")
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
    apps=[a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id() and a.get_id()!=LAUNCHER]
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
