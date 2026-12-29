#!/usr/bin/env python3
"""Exercise installation, switching and rollback on a private copy of this desktop."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
home = Path.home()
if os.getuid() == 0 or not __debug__:
    sys.exit("Run as a desktop user with Python assertions enabled")


def hash_file(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory() as temp:
    user = Path(temp)
    cfg = user/".config/niti-vala"
    cfg.mkdir(parents=True)
    real = home/".config/niti-vala"
    shutil.copytree(real/"styles", cfg/"styles")
    shutil.copyfile(real/"colors.scss", cfg/"colors.scss")
    main = cfg/"styles/main.scss"
    initial = home/".local/state/okolitsa-shell/original-main.scss"
    if initial.exists():
        shutil.copyfile(initial, main)
    (cfg/"styles/okolitsa-shell.scss").unlink(missing_ok=True)
    previous = hash_file(main)
    grid = cfg/"appgrid.json"
    settings = user/".local/share/okolitsa-themes/bin/niri-settings"
    settings.parent.mkdir(parents=True)
    backup = home/".local/state/okolitsa-shell/settings-before"
    shutil.copy2(backup if backup.exists() else home/".local/share/okolitsa-themes/bin/niri-settings", settings)
    entry = user/".local/share/applications/org.plafon.NitiSettings.desktop"
    entry.parent.mkdir(parents=True)
    entry.write_text(f'# Managed by okolitsa-themes\n[Desktop Entry]\nExec="{settings}"\n')
    binary = hash_file(settings)
    env = dict(os.environ, HOME=str(user), XDG_CONFIG_HOME=str(user/".config"),
               XDG_DATA_HOME=str(user/".local/share"), XDG_STATE_HOME=str(user/".local/state"))
    helper = user/".local/bin/okolitsa-shell"

    def run(*args, ok=True):
        p = subprocess.run(args, env=env, capture_output=True, text=True, timeout=30)
        assert (p.returncode == 0) == ok, (args, p.stdout, p.stderr)
        return p.stdout.strip()

    gtk=user/".config/gtk-4.0/gtk.css"
    gtk.parent.mkdir()
    baseline="/* user customisation */\n"
    gtk.write_text(baseline)
    (cfg/"panel.json").write_text('{"zones":{"left":["niti-workspaces","niti-tasks"]}}')
    initial_panel=(cfg/"panel.json").read_bytes()
    niri=user/".config/niri"
    niri.mkdir()
    (niri/"binds.kdl").write_text("binds {\n}\n")
    (niri/"config.kdl").write_text('include "binds.kdl"\n')
    run(sys.executable, here/"manage.py", "install")
    assert "Mod+Alt+Space" in (niri/"binds.kdl").read_text()
    assert json.loads((cfg/"panel.json").read_text())["zones"]["left"][0]=="okolitsa-menu"
    assert (user/".local/share/icons/Okolitsa-Light/scalable/apps/kitty.svg").exists()
    for mode, ink, tile in [("Light","#096b5c","#d5f3e9"),("Dark","#75e2c6","#123934")]:
        icon=user/f".local/share/icons/Okolitsa-{mode}/scalable/apps/org.okolitsa.Takt.svg"
        svg=icon.read_text()
        assert ink in svg and tile in svg
    assert hash_file(settings) == hash_file(here/"niri-settings")
    print("OK install")
    run(helper, "set", "panel", "apps")
    meta = user/".local/state/okolitsa-shell/install.json"
    rec = json.loads(meta.read_text())
    rec.pop("version")
    meta.write_text(json.dumps(rec))
    run(sys.executable, here/"manage.py", "upgrade")
    assert run(helper, "status") == "panel apps calendar notifications power widgets overlays dialogs settings gtk lock icons commands"
    run(helper, "set", "notifications")
    run(sys.executable, here/"manage.py", "upgrade")
    assert run(helper, "status") == "notifications"
    run(helper, "off")
    run(sys.executable, here/"manage.py", "upgrade")
    assert run(helper, "status") == "off"
    print("OK upgrade and preserve selection")
    # Each combination of the new components runs with an independently varying old set.
    keys=("panel","shade","apps","calendar","notifications","power","widgets","overlays","dialogs","settings","gtk","lock")
    masks = [m+m[::-1] for m in itertools.product([0,1],repeat=6)]
    masks += [tuple(int(i == j) for i in range(12)) for j in range(12)]
    masks += [tuple(int(i != j) for i in range(12)) for j in range(12)]
    for mask in masks:
        parts = [k for k,v in zip(keys,mask) if v]
        expect = " ".join(parts) or "off"
        assert run(helper, "set", *parts) == expect
        assert run(helper, "status") == expect
        assert grid.exists() == bool(mask[2])
        assert gtk.read_text().endswith(baseline)
        assert gtk.read_text().startswith("@import") == bool(mask[10] or mask[11])
        assert (gtk.parent/"okolitsa-shell.css").exists() == bool(mask[10] or mask[11])
        if grid.exists():
            assert json.loads(grid.read_text()) == {"show_labels": True}
        print("OK", expect)
    run(helper, "off")
    assert hash_file(main) == previous and not grid.exists()
    assert (niri/"binds.kdl").read_text()=="binds {\n}\n"
    assert (cfg/"panel.json").read_bytes()==initial_panel
    run(helper,"set","commands")
    run(helper,"set","icons")
    run(helper,"set","icons","commands")
    run(helper,"off")
    assert (cfg/"panel.json").read_bytes()==initial_panel
    assert not (user/".local/bin/okolitsa-menu").exists()
    print("OK menu, workspace order, icons and shortcut rollback")
    custom = {"pages": [{"items": ["example"]}], "show_labels": False}
    grid.write_text(json.dumps(custom))
    run(helper, "on")
    assert json.loads(grid.read_text()) == custom
    run(helper, "off")
    assert json.loads(grid.read_text()) == custom
    print("OK preserve user ordering and explicit label choice")
    source = user/".local/share/okolitsa-shell/okolitsa-shell.scss"
    raw = source.read_bytes()
    source.write_bytes(raw + b"\n.bad { invalid-css-key: 31px; }\n")
    run(helper, "on", ok=False)
    assert hash_file(main) == previous
    source.write_bytes(raw)
    print("OK reject invalid CSS before deployment")
    run(helper, "on")
    run(sys.executable, here/"manage.py", "uninstall")
    assert hash_file(settings) == binary and hash_file(main) == previous
    assert gtk.read_text() == baseline
    assert json.loads(grid.read_text()) == custom and not helper.exists()
    print("OK uninstall, previous settings and style restored byte for byte")
    # Keep an executable gallery binary, just as install-settings.py --stock does.
    entry.unlink()
    run(sys.executable, here/"manage.py", "install")
    assert "niri-settings" not in json.loads(meta.read_text())["files"]
    assert hash_file(settings) == binary
    run(sys.executable, here/"manage.py", "upgrade")
    run(sys.executable, here/"manage.py", "uninstall")
    assert hash_file(settings) == binary and not entry.exists()
    assert hash_file(main) == previous and (cfg/"panel.json").read_bytes() == initial_panel
    print("OK stock settings preserved across reinstall, upgrade and removal")
