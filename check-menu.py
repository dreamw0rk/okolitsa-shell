#!/usr/bin/env python3
"""Read-only command catalogue, layer support, real desktop icon and shortcut checks."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path.home()/".local/share/okolitsa-shell"))
import menu
from okolitsa_i18n import tr
import icons
import desktop

if not __debug__:
    sys.exit("Run without Python -O")
lists=menu.build_lists()
for section,items in lists.items():
    assert items,section
    for item in items:
        assert item.icon in icons.PATHS, item
        if item.kind=="open":
            assert item.value in lists
        if item.kind=="launch":
            assert item.value.should_show()
print("Menu sections",[(k,len(v)) for k,v in lists.items()])
for term,kind,printed in [
    ("tok","theme","Tokyo Night"),
    ("звук","settings","Звук"),
    ("ыуеештпы","open","Настройки"),("настр","open","Настройки"),
    ("calendar","popup","Календарь"),("wifi","settings","Сеть"),
    ("wallpaper","settings","Выбрать обои"),
    ("обои","settings","Выбрать обои")]:
    matches=menu.matches(lists,"home",term)
    # Multi-wallpaper themes expose two navigation commands before the picker.
    if term=="обои" and any(row.kind=="wall" for row in lists["style"]):
        assert [(row.kind,row.value) for row in matches[:2]]==[("wall","next"),("wall","prev")]
        matches=matches[2:]
    pick=matches[0]
    assert (pick.kind,pick.title)==(kind,tr(printed)),(term,pick)
    print("OK",term,printed)
assert not menu.matches(lists,"home","@xyz?789")
assert menu.Layer.is_supported()
settings=json.loads(menu.command("nitisetctl","ui","pages"))['pages']
assert {menu.page_id(x.value) for x in lists["settings"] if x.kind=="settings"}=={x["id"] for x in settings}
assert not any(row.kind in ("launch","focus","timer") for row in lists["apps"] + lists["windows"])
assert lists["home"][0].value == (("search",) if menu.applications.takt_command() else "Launcher")
print("OK shortcuts without an application or window index")
for mode in desktop.THEMES:
    root=desktop.ICONS/mode
    for file in root.glob("*/*/*.svg"):
        icon=menu.GdkPixbuf.Pixbuf.new_from_file_at_scale(str(file),64,64,True)
        assert icon.get_width()==64
        data=bytes(icon.get_pixels())[3::4]
        assert max(data)>128 and min(data)==0,file
    assert len(list(root.glob("*/*/*.svg")))==len(icons.APPS)+len(icons.SYMBOLS)
    print("OK",mode,len(icons.APPS),"apps",len(icons.SYMBOLS),"symbolic SVG")
assert desktop.registry().should_load(desktop.ID)
zones=json.loads(desktop.PANEL.read_text())["zones"]
assert sum(zones.get(k,[]).count(desktop.ID) for k in ("left","center","right")) == 1
assert not desktop.owned_widget(desktop.OLD_WIDGET)
assert desktop.BINDS.read_text().count(desktop.TAG)==1
print("OK Niti registry, panel zone and Niri binding")
