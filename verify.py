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
    dropins = [user/".config/systemd/user"/(name+".service.d")/"90-okolitsa-grid.conf"
               for name in ("niti", "niti-appgrid")]
    libraries = user/".local/share/okolitsa-shell/niti"
    pins = user/".config/niti/launcher-pinned.json"
    pins.parent.mkdir(parents=True)
    favorites = b'["kitty", "org.gnome.Nautilus"]\n'
    pins.write_bytes(favorites)
    settings = user/".local/share/okolitsa-themes/bin/niri-settings"
    settings.parent.mkdir(parents=True)
    entry = user/".local/share/applications/org.plafon.NitiSettings.desktop"
    autostart = user/".config/autostart/org.plafon.NitiSettings.autostart.desktop"
    controls = user/".local/share/okolitsa-shell/controls.py"
    backups = user/".local/state/okolitsa-shell/legacy-settings"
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
    assert run(helper, "grid", "status") == "stock"
    assert not libraries.exists() and not any(f.exists() for f in dropins)
    assert not grid.exists()
    run(helper, "grid", "legacy", ok=False)
    assert not any(f.exists() for f in dropins)
    assert "Mod+Alt+Space" in (niri/"binds.kdl").read_text()
    assert json.loads((cfg/"panel.json").read_text())["zones"]["left"][0]=="okolitsa-shell"
    extensions = user/".local/share/niti-vala/extensions"
    widget = extensions/"okolitsa-shell"
    legacy = extensions/"okolitsa-menu"
    assert (widget/"current/libokolitsa-shell.so").is_file() and not legacy.exists()
    assert (user/".local/share/icons/Okolitsa-Light/scalable/apps/kitty.svg").exists()
    for mode, ink, tile in [("Light","#096b5c","#d5f3e9"),("Dark","#75e2c6","#123934")]:
        icon=user/f".local/share/icons/Okolitsa-{mode}/scalable/apps/org.okolitsa.Takt.svg"
        svg=icon.read_text()
        assert ink in svg and tile in svg
    assert not any(p.exists() for p in (settings,entry,autostart,backups))
    assert controls.is_file()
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
    assert (widget/"enabled").read_text().strip() == "1"
    assert not (user/".local/bin/okolitsa-menu").is_symlink()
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
        assert not grid.exists() and not any(f.exists() for f in dropins)
        assert gtk.read_text().endswith(baseline)
        assert gtk.read_text().startswith("@import") == any(mask[9:])
        assert (gtk.parent/"okolitsa-shell.css").exists() == any(mask[9:])
        if any(mask[9:]):
            css = (gtk.parent/"okolitsa-shell.css").read_text()
            assert ("window.morning .navigation-sidebar" in css) == bool(mask[9])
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
    custom_drop = b"[Service]\n# user setting\n"
    dropins[0].parent.mkdir(parents=True, exist_ok=True)
    dropins[0].write_bytes(custom_drop)
    user_grid = b'{"pages":[{"items":["folder-1","example"]}],"folders":[]}\n'
    grid.write_bytes(user_grid)
    for command in [("set","apps"), ("set","panel"), ("on",), ("off",)]:
        run(helper, *command)
        assert grid.read_bytes() == user_grid and pins.read_bytes() == favorites
        assert dropins[0].read_bytes() == custom_drop and not dropins[1].exists()
    print("OK stock grid, labels, folders, favorites and foreign service files untouched")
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
    assert not settings.exists() and not controls.exists() and hash_file(main) == previous
    assert not widget.exists() and not legacy.exists()
    assert gtk.read_text() == baseline
    assert json.loads(grid.read_text()) == custom and not helper.exists()
    print("OK uninstall, previous settings and style restored byte for byte")
    # Keep an executable gallery binary, just as install-settings.py --stock does.
    settings.write_bytes(b"untracked gallery")
    settings.chmod(0o700)
    binary = hash_file(settings)
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text("[Desktop Entry]\nExec=custom-settings\n")
    foreign = entry.read_bytes()
    run(sys.executable, here/"manage.py", "install")
    assert "niri-settings" not in json.loads(meta.read_text())["files"]
    assert hash_file(settings) == binary
    run(sys.executable, here/"manage.py", "upgrade")
    run(sys.executable, here/"manage.py", "uninstall")
    assert hash_file(settings) == binary and entry.read_bytes() == foreign
    entry.unlink()
    assert hash_file(main) == previous and (cfg/"panel.json").read_bytes() == initial_panel
    assert dropins[0].read_bytes() == custom_drop and not dropins[1].exists()
    assert not libraries.exists() and pins.read_bytes() == favorites
    print("OK stock settings preserved across reinstall, upgrade and removal")

    # Optional migration test using a trusted, unpacked release for this architecture.
    if len(sys.argv) == 3 and sys.argv[1] == "--previous":
        previous_installer = Path(sys.argv[2]).resolve()/"manage.py"
        dropins[0].unlink()
        grid.write_bytes(user_grid)
        # Full older build, both overrides and a gallery payload separate from the profile.
        shutil.copy2(previous_installer.parent/"themes/niri-settings", settings)
        autostart.parent.mkdir(parents=True, exist_ok=True)
        for path, suffix in ((entry, ""), (autostart, " --background")):
            path.write_text(f'# Managed by okolitsa-themes\n[Desktop Entry]\nExec="{settings}"{suffix}\n')
        catalog = settings.parent.parent/"catalog.json"
        catalog.write_bytes(b'{"00-okolitsa":{},"omarchy-test":{}}')
        run(sys.executable, previous_installer, "install")
        old_files = {p.name:p.read_bytes() for p in (entry, autostart, settings)}
        run(helper, "set", "panel", "apps")
        assert (legacy/"current/libokolitsa-menu.so").exists()
        old_services = [f.read_bytes() for f in dropins]
        old_libs = {p:hash_file(p) for p in libraries.iterdir()}
        assert len(old_libs) == 2 and all(b"LD_LIBRARY_PATH=" in d for d in old_services)
        assert json.loads(grid.read_bytes())["show_labels"] is True
        run(sys.executable, here/"manage.py", "upgrade")
        assert not any(p.exists() for p in (entry,autostart,settings))
        assert "niri-settings" not in json.loads(meta.read_text())["files"]
        assert controls.is_file() and catalog.read_bytes() == b'{"00-okolitsa":{},"omarchy-test":{}}'
        assert {p.name:p.read_bytes() for p in backups.glob("*/*")} == old_files
        assert not legacy.exists() and (widget/"current/libokolitsa-shell.so").is_file()
        assert not (controls.parent/"libokolitsa-menu.so").exists()
        assert json.loads((cfg/"panel.json").read_bytes())["zones"]["left"][0] == "okolitsa-shell"
        print("OK previous Settings executable, launcher and autostart archived, catalog intact")
        print("OK old menu migrated to the sole unified widget")
        assert run(helper, "status") == "panel apps"
        assert run(helper, "grid", "status") == "legacy"
        run(helper, "set", "panel")
        assert [f.read_bytes() for f in dropins] == old_services
        run(helper, "set", "panel", "apps")
        assert [f.read_bytes() for f in dropins] == old_services
        assert run(helper, "grid", "stock") == "stock"
        assert not any(f.exists() for f in dropins)
        assert json.loads(grid.read_bytes()) == json.loads(user_grid)
        assert run(helper, "status") == "panel apps"
        assert pins.read_bytes() == favorites
        run(helper, "off")
        run(helper, "on")
        run(sys.executable, here/"manage.py", "upgrade")
        assert run(helper, "grid", "status") == "stock"
        assert not any(f.exists() for f in dropins)
        assert {p:hash_file(p) for p in libraries.iterdir()} == old_libs
        print("OK active legacy grid retained through upgrade, independent style switch and migration")

        library = next(iter(old_libs))
        original_lib = library.read_bytes()
        library.write_bytes(b"damaged")
        run(helper, "grid", "legacy", ok=False)
        assert not any(f.exists() for f in dropins)
        library.write_bytes(original_lib)
        dropins[1].write_bytes(custom_drop)
        run(helper, "grid", "legacy", ok=False)
        assert not dropins[0].exists() and dropins[1].read_bytes() == custom_drop
        dropins[1].unlink()
        assert run(helper, "grid", "legacy") == "legacy"
        assert [f.read_bytes() for f in dropins] == old_services
        dropins[0].write_bytes(custom_drop)
        assert run(helper, "grid", "status") == "mixed"
        assert run(helper, "grid", "stock") == "stock"
        assert dropins[0].read_bytes() == custom_drop and not dropins[1].exists()
        run(sys.executable, here/"manage.py", "uninstall")
        assert not any(p.exists() for p in old_libs)
        assert dropins[0].read_bytes() == custom_drop and pins.read_bytes() == favorites
        print("OK legacy integrity checks, conflict, explicit restore, mixed state and removal")

        dropins[0].unlink()
        grid.write_bytes(user_grid)
        run(sys.executable, previous_installer, "install", "--styles-only")
        run(helper, "set", "panel")
        run(sys.executable, here/"manage.py", "upgrade")
        assert run(helper, "grid", "status") == "stock"
        assert run(helper, "status") == "panel"
        run(helper, "set", "apps")
        assert not any(f.exists() for f in dropins)
        run(sys.executable, here/"manage.py", "uninstall")
        assert not any(p.exists() for p in old_libs)
        assert hash_file(main) == previous and pins.read_bytes() == favorites
        print("OK inactive grid remains inactive on upgrade and apps selection")
