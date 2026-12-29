#!/usr/bin/env python3
"""Offline diagnostics for menu, grid and settings rollback, using a disposable HOME. No session required."""
import ctypes
import os
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
PANEL = b'{"zones":{"left":["niti-workspaces"]}}\n'
EDIT = b'{"zones":{"left":["niti-workspaces","niti-tasks"]}}\n'
BINDS = b"binds {\n}\n"
CUSTOM = b"[Service]\n# existing user drop-in\n"


def probe(mode):
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        gi = Mock()
        with patch.dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=""), \
             patch.dict(sys.modules, {"gi": gi, "gi.repository": gi.repository}), \
             patch.object(sys, "path", [str(ROOT), *sys.path]), \
             patch("subprocess.run") as run:
            import desktop as d
            shell = runpy.run_path(str(ROOT / "okolitsa-shell"))
            if d.HOME != home or shell["HOME"] != home or d.LIVE:
                raise RuntimeError("Expected an isolated profile")
            configure, write = shell["configure"], shell["write"]
            write(shell["MAIN"], b"/* base */\n")
            write(shell["STYLES"] / ".shipped", b"")
            write(d.ROOT / shell["SCSS"].name, b"")
            write(d.ROOT / "menu.py", b"")
            write(d.BINDS, BINDS)
            write(d.PANEL, PANEL)
            d.STATE.mkdir(parents=True)
            d.EXE.parent.mkdir(parents=True)
            units = home / ".config/systemd/user"
            drop = units / "niti.service.d/90-okolitsa-grid.conf"
            for lib in ("launcher", "applications"):
                write(d.ROOT / f"niti/libniti-{lib}-1.0.so.0", b"stub")
            if mode == "conflict":
                write(drop, CUSTOM)
            reg = Mock()
            reg.is_enabled.return_value = False

            def enable(_widget, value):
                reg.is_enabled.return_value = value

            def register():
                write(d.WIDGET / d.STAMP, b"owned")
                reg.set_enabled(d.ID, True)
                if mode == "concurrent":
                    write(d.PANEL, EDIT)

            reg.set_enabled.side_effect = enable
            with patch.dict(configure.__globals__, validate=Mock()), \
                 patch.object(d, "registry", return_value=reg), \
                 patch.object(d, "register_widget", register):
                try:
                    configure(["commands", "apps"])
                except ValueError as exc:
                    if mode == "control":
                        raise
                    print(mode, str(exc).replace(tmp, "~"))
                else:
                    if mode != "control":
                        raise RuntimeError("Expected the attempted change to fail")
                off_ok = True
                try:
                    configure([])  # same operation as 'off' after the attempted change
                except ValueError as exc:
                    off_ok = False
                    print(mode, "off:", str(exc).replace(tmp, "~"))

            if any(c.args[0][:2] != ["niri", "validate"] for c in run.call_args_list):
                raise RuntimeError("Unexpected external command")
            after = {
                "off": off_ok,
                "panel.json": d.PANEL.read_bytes() == (EDIT if mode == "concurrent" else PANEL),
                "binds.kdl": d.BINDS.read_bytes() == BINDS,
                "menu symlink": not d.EXE.is_symlink(),
                "menu enabled": not reg.is_enabled(d.ID),
                "drop-in": d.raw(drop) == (CUSTOM if mode == "conflict" else None),
                "main.scss": shell["MAIN"].read_bytes() == b"/* base */\n",
            }
            return [name for name, ok in after.items() if not ok]


def probe_stock():
    """Exercise the --stock decision without GTK, real .desktop files or a launch."""
    with tempfile.TemporaryDirectory() as tmp:
        gi = Mock()
        gi.Gtk.Application = gi.Adw.Application = object
        with patch.dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=""), \
             patch.dict(sys.modules, {"gi": Mock(), "gi.repository": gi}), \
             patch.object(sys, "path", [str(ROOT), *sys.path]), \
             patch.object(sys, "argv", ["install-settings.py", "--stock"]), \
             patch.object(ctypes, "CDLL"), \
             patch("subprocess.Popen", side_effect=AssertionError("Unexpected subprocess")), \
             patch("os.getuid", return_value=1000):
            settings = runpy.run_path(str(ROOT / "themes/install-settings.py"))
            menu = runpy.run_path(str(ROOT / "menu.py"))
            panel = runpy.run_path(str(ROOT / "packaging/niti/panel.py"))
            home = Path(tmp)
            binary = settings["binary"]
            if not binary.is_relative_to(home) or menu["HOME"] != home or panel["HOME"] != home:
                raise RuntimeError("Expected an isolated profile")
            binary.parent.mkdir(parents=True)
            binary.write_bytes(b"stub")
            source = home / "source"
            source.mkdir()
            launchers = []
            for _, dest, name in settings["launchers"]:
                if not dest.is_relative_to(home):
                    raise RuntimeError("Unexpected launcher path")
                (source / name).write_text("Exec=niri-settings\n")
                dest.mkdir(parents=True, exist_ok=True)
                (dest / name).write_text(settings["mark"] + "Exec=stub\n")
                launchers.append((source, dest, name))
            with patch.dict(settings["main"].__globals__, launchers=launchers):
                settings["main"]()
            launch = Mock()
            windows = [{"app_id": "org.plafon.NitiSettings", "id": 1}]
            with patch.dict(menu["settings_route"].__globals__, launch=launch,
                            live_windows=lambda: windows, command=Mock()):
                menu["settings_route"](None)
            after = {
                "launchers": all(not (dest / name).exists() for _, dest, name in launchers),
                "menu route": launch.call_args.args[0] != binary,
                "install plan": "--styles-only" in panel["plan"]("install"),
            }
            return [name for name, ok in after.items() if not ok]


if __name__ == "__main__":
    failed = False
    for case in ("control", "conflict", "concurrent", "stock"):
        differences = probe_stock() if case == "stock" else probe(case)
        print(case, "FAIL — " + ", ".join(differences) if differences else "OK")
        failed |= bool(differences)
    sys.exit(int(failed))
