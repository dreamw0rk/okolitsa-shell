#!/usr/bin/env python3
"""Offline diagnostics for menu, grid and settings rollback, using a disposable HOME. No session required."""
import ctypes
import json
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
EDIT_BINDS = b"// user edit\nbinds {\n}\n"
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
            grid_drop = units / "niti-appgrid.service.d/90-okolitsa-grid.conf"
            if mode == "stock-apps":
                # A visual change must not parse AppGrid's private format, touch
                # service configuration, require libraries or restart either unit.
                write(shell["GRID"], b"unrecognized future format")
                write(drop, CUSTOM)
                with patch.dict(configure.__globals__, validate=Mock()), \
                     patch.object(d, "LIVE", True), \
                     patch.object(d, "plan_grid", side_effect=AssertionError("grid touched")):
                    for parts in (["apps"], ["panel"], ["panel", "apps"], []):
                        configure(parts)
                        if (b"okolitsaShell.apps;" in shell["MAIN"].read_bytes()) != ("apps" in parts):
                            raise AssertionError("Style selection did not follow apps")
                        if d.raw(drop) != CUSTOM or grid_drop.exists() or run.called:
                            raise AssertionError("A style change touched a service")
                        if shell["GRID"].read_bytes() != b"unrecognized future format":
                            raise AssertionError("A style change modified the application grid")
                return []
            files = {}
            for lib in d.GRID_LIBS:
                path = d.ROOT / "niti" / lib
                write(path, b"stub")
                files[lib] = d.hashfile(path)
            write(d.STATE / "install.json", json.dumps({"files": files, "widget": "manual"}).encode())
            if mode == "conflict":
                write(drop, CUSTOM)
            reg = Mock()
            reg.is_enabled.return_value = False
            reg.current_version.return_value = d.VERSION
            reg.remove.side_effect = lambda _id: (d.WIDGET / d.STAMP).unlink()
            restarts = []

            def command(argv, **kwargs):
                if argv[:2] == ["niri", "validate"]:
                    return
                if mode != "restart" or argv[:2] != ["systemctl", "--user"]:
                    raise AssertionError(f"Unexpected external command {argv}")
                if argv[2] == "restart":
                    restarts.append((d.raw(drop), d.raw(grid_drop), d.raw(d.PANEL)))
                    if len(restarts) == 1:
                        raise OSError("injected restart failure")

            def profile_write(path, body):
                if path == shell["META"] and body and b"grid_hash" in body:
                    if mode == "late-edit":
                        write(d.PANEL, EDIT)
                        write(grid_drop, CUSTOM)
                    if mode in ("late-edit", "state"):
                        raise OSError("injected state failure")
                write(path, body)

            def enable(_widget, value):
                reg.is_enabled.return_value = value

            def register():
                module = d.WIDGET / "current" / ("lib" + d.ID + ".so")
                write(module, b"stub")
                write(d.WIDGET / d.STAMP, d.hashfile(module).encode())
                reg.set_enabled(d.ID, True)
                if mode == "concurrent":
                    write(d.PANEL, EDIT)
                elif mode == "binds":
                    write(d.BINDS, EDIT_BINDS)
                elif mode == "grid-race":
                    write(grid_drop, CUSTOM)

            reg.set_enabled.side_effect = enable
            run.side_effect = command
            success = mode in ("control", "custom-off")
            with patch.dict(configure.__globals__, validate=Mock(), write=profile_write), \
                 patch.object(d, "LIVE", mode == "restart"), \
                 patch.object(d, "registry", return_value=reg), \
                 patch.object(d, "register_widget", register):
                try:
                    # Exercise explicit compatibility mode. Plain apps has no grid side effects.
                    configure(["commands", "apps"], "legacy")
                except (ValueError, OSError) as exc:
                    if success:
                        raise
                    if mode in ("state", "late-edit", "restart") and not str(exc).startswith("injected"):
                        raise
                    print(mode, str(exc).replace(tmp, "~"))
                else:
                    if not success:
                        raise RuntimeError("Expected the attempted change to fail")
                    if (not reg.is_enabled(d.ID) or not d.EXE.is_symlink() or
                            d.ID not in json.loads(d.PANEL.read_bytes())["zones"]["left"] or
                            b"Mod+Alt+Space" not in d.BINDS.read_bytes() or
                            d.raw(drop) != d.GRID_ENV or d.raw(grid_drop) != d.GRID_ENV):
                        raise AssertionError("Incomplete installation")
                    if mode == "custom-off":
                        write(grid_drop, CUSTOM)
                if mode == "conflict" and (reg.set_enabled.called or run.called):
                    raise AssertionError("Conflict was not detected before activation")
                if mode == "restart" and (len(restarts) != 2 or
                        restarts[0][:2] != (d.GRID_ENV, d.GRID_ENV) or
                        restarts[1] != (None, None, PANEL)):
                    raise AssertionError("Services did not restart on the restored profile")
                if not success and (shell["META"].exists() or shell["SCSS"].exists()
                                    or shell["GRID"].exists() or (d.WIDGET / d.STAMP).exists()):
                    raise AssertionError("Failed operation left a partial profile")
                off_ok = True
                try:
                    configure([], "stock")  # same operation as 'off' after the attempted change
                    configure([], "stock")  # repeated off must be safe
                except ValueError as exc:
                    off_ok = False
                    print(mode, "off:", str(exc).replace(tmp, "~"))

            after = {
                "off": off_ok,
                "panel.json": d.PANEL.read_bytes() == (EDIT if mode in ("concurrent", "late-edit") else PANEL),
                "binds.kdl": d.BINDS.read_bytes() == (EDIT_BINDS if mode == "binds" else BINDS),
                "menu symlink": not d.EXE.is_symlink(),
                "menu enabled": not reg.is_enabled(d.ID),
                "drop-in": d.raw(drop) == (CUSTOM if mode == "conflict" else None),
                "grid drop-in": d.raw(grid_drop) == (CUSTOM if mode in ("grid-race", "custom-off", "late-edit") else None),
                "appgrid.json": not shell["GRID"].exists(),
                "state.json": json.loads(shell["META"].read_bytes()) == ({"paused_widget": True} if success else {}),
                "main.scss": shell["MAIN"].read_bytes() == b"/* base */\n",
            }
            return [name for name, ok in after.items() if not ok]


def probe_widget():
    """Exercise a two-button migration and a failure after both files changed."""
    with tempfile.TemporaryDirectory() as tmp, \
         patch.dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=""), \
         patch.dict(sys.modules, {"gi": Mock(), "gi.repository": Mock()}), \
         patch.object(sys, "path", [str(ROOT), *sys.path]), \
         patch("subprocess.run") as run:
        from contextlib import ExitStack
        import desktop as d
        if d.HOME != Path(tmp) or d.LIVE:
            raise RuntimeError("Expected an isolated profile")
        shell = runpy.run_path(str(ROOT / "okolitsa-shell"))
        write = shell["write"]
        reg = Mock()
        reg.is_enabled.return_value = False
        reg.current_is_safe.return_value = True
        module = d.OLD_WIDGET/"current"/("lib"+d.OLD_ID+".so")
        write(module, b"old module")
        write(d.OLD_WIDGET/d.STAMP, d.hashfile(module).encode())
        write(d.WIDGET/"current/panel.py", b"catalog")
        write(d.BINDS, BINDS)
        write(d.ROOT/"menu.py", b"menu")
        d.EXE.parent.mkdir(parents=True)
        d.STATE.mkdir(parents=True)
        both = b'{"zones":{"left":["clock","okolitsa-menu"],"center":["tray"],"right":["a","okolitsa-shell","b"]}}'
        write(d.PANEL, both)
        state = {"original_panel": PANEL.decode()}
        with patch.object(d, "registry", return_value=reg):
            with ExitStack() as undo:
                change = d.ProfileChange(write, undo)
                d.apply_commands(True, True, False, True, state.copy(), change)
                if d.OLD_WIDGET.exists() or not d.EXE.is_symlink():
                    raise AssertionError("Migration did not run")
                # Leave the transaction without committing, as on a late error.
            if (d.PANEL.read_bytes() != both or d.BINDS.read_bytes() != BINDS
                    or d.EXE.is_symlink() or module.read_bytes() != b"old module"):
                raise AssertionError("Migration rollback lost the original menu")
            with ExitStack() as undo:
                change = d.ProfileChange(write, undo)
                d.apply_commands(True, True, False, True, state, change)
                change.commit()
            with ExitStack() as undo:
                change = d.ProfileChange(write, undo)
                d.apply_commands(False, True, False, False, state, change)
                change.commit()
        only_old = b'{"zones":{"center":["clock","okolitsa-menu","tray"]}}'
        moved = d.updated_panel(only_old, True, {}, migrate=True)
        foreign = d.updated_panel(only_old, True, {}, migrate=False)
        collapsed = d.updated_panel(b'{"zones":{"left":["okolitsa-shell","okolitsa-shell"],"right":["okolitsa-shell"]}}', True, {})
        result = {
            "catalog position": json.loads(d.PANEL.read_bytes())["zones"] ==
                {"left":["clock"],"center":["tray"],"right":["a",d.ID,"b"]},
            "legacy slot": json.loads(moved)["zones"]["center"] == ["clock",d.ID,"tray"],
            "foreign menu": d.OLD_ID in json.loads(foreign)["zones"]["center"],
            "deduplicated": collapsed.count(d.ID.encode()) == 1,
            "no consent changes": not (reg.set_enabled.called or reg.mark_consented.called or reg.activate.called),
            "removed shortcut": not d.EXE.is_symlink() and d.BINDS.read_bytes() == BINDS,
            "no second widget": not d.OLD_WIDGET.exists() and (d.WIDGET/"current/panel.py").is_file(),
            "isolated": all(c.args[0][:2] == ["niri","validate"] for c in run.call_args_list),
        }
        return [name for name, ok in result.items() if not ok]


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
            import stock_settings as stock
            binary = stock.PROGRAM
            if not binary.is_relative_to(home) or menu["HOME"] != home or panel["HOME"] != home:
                raise RuntimeError("Expected an isolated profile")
            binary.parent.mkdir(parents=True)
            binary.write_bytes(b"stub")
            binary.chmod(0o700)
            for dest in stock.ENTRIES:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(stock.MARK + f'[Desktop Entry]\nExec="{binary}"\n'.encode())
            launch, command = Mock(), Mock()
            windows = [{"app_id": "org.plafon.NitiSettings", "id": 1}]
            with patch.dict(menu["settings_route"].__globals__, launch=launch,
                            live_windows=lambda: windows, command=command):
                menu["settings_route"](None)
                launch.assert_called_once_with("niri-settings")
                launch.reset_mock()
                menu["settings_route"]("appearance")
                command.assert_any_call("nitisetctl", "ui", "open", "tuner-niri-appearance", timeout=20)
                launch.assert_called_once_with("niri-settings")
            original = {p:p.read_bytes() for p in (*stock.ENTRIES, binary)}
            try:
                with stock.use_stock(stock.hashlib.sha256(b"stub").hexdigest()):
                    if any(p.exists() for p in original):
                        raise AssertionError("Previous overrides still active")
                    raise ValueError("cancel upgrade")
            except ValueError as e:
                if str(e) != "cancel upgrade":
                    raise
            if any(p.read_bytes() != body for p,body in original.items()):
                raise AssertionError("Lost settings on rollback")
            settings["main"]()
            settings["main"]()
            if any(p.exists() for p in stock.ENTRIES):
                raise AssertionError("Legacy launcher survived")
            entry, autostart = stock.ENTRIES
            entry.write_bytes(stock.MARK + b"Exec=custom\n")
            autostart.symlink_to(binary)
            with stock.use_stock("different"):
                pass
            after = {
                "manual edit": entry.read_bytes() == stock.MARK + b"Exec=custom\n",
                "symlink": autostart.is_symlink(),
                "retained binary": binary.read_bytes() == b"stub",
                "install plan": panel["plan"]("install")[-1] == "install",
            }
            return [name for name, ok in after.items() if not ok]


if __name__ == "__main__":
    failed = False
    for case in ("stock-apps", "control", "conflict", "concurrent", "binds", "grid-race",
                 "custom-off", "state", "late-edit", "restart", "stock", "widget"):
        special = {"stock": probe_stock, "widget": probe_widget}
        differences = special[case]() if case in special else probe(case)
        print(case, "FAIL — " + ", ".join(differences) if differences else "OK")
        failed |= bool(differences)
    sys.exit(int(failed))
