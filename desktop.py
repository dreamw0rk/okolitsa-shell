"""User-scoped command widget, menu binding and reversible icon theme."""
from pathlib import Path
from okolitsa_i18n import tr
import hashlib
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import tempfile
import time

import gi
gi.require_version("NitiPluginReg","1.0")
from gi.repository import Gio, GLib, NitiPluginReg
from icons import create_themes

HOME=Path.home()
ROOT=HOME/".local/share/okolitsa-shell"
STATE=HOME/".local/state/okolitsa-shell"
NIRI=HOME/".config/niri"
BINDS=NIRI/"binds.kdl"
PANEL=HOME/".config/niti-vala/panel.json"
ICONS=HOME/".local/share/icons"
THEMES=("Okolitsa-Light","Okolitsa-Dark")
ID="okolitsa-shell"
OLD_ID="okolitsa-menu"
EXT=HOME/".local/share/niti-vala/extensions"
WIDGET=EXT/ID
OLD_WIDGET=EXT/OLD_ID
EXE=HOME/".local/bin"/OLD_ID
LIVE=str(HOME)==pwd.getpwuid(os.getuid()).pw_dir and bool(os.getenv("XDG_RUNTIME_DIR"))
STAMP=".okolitsa-owned"
# The local module has its own version sequence. A signed release can replace it.
VERSION="0.1.0"
TAG="// okolitsa-shell-menu"


def raw(path):
    if path.is_symlink():
        raise ValueError(tr("Символическая ссылка вместо настроек {path}").format(path=path))
    return path.read_bytes() if path.is_file() else None


def hashfile(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gsettings():
    return Gio.Settings.new("org.gnome.desktop.interface")


def update_icons(force=False):
    if not LIVE:
        return
    g=gsettings()
    current=g.get_string("icon-theme")
    if not force and current not in (*THEMES,"Runy-Dark","Runy-Light"):
        return
    target=THEMES[g.get_string("color-scheme")=="prefer-dark"]
    if current!=target and (ICONS/target/STAMP).is_file():
        if not g.set_string("icon-theme",target):
            raise ValueError(tr("Не удалось переключить значки GTK"))
        Gio.Settings.sync()
        restart_grid()


def restart_grid():
    if LIVE:
        subprocess.run(["systemctl","--user","try-restart","niti-appgrid.service"],timeout=10,check=False)


def restore_theme(previous):
    if not LIVE:return
    g=gsettings()
    if g.get_string("icon-theme") in THEMES:
        if previous in ("Runy-Dark","Runy-Light"):
            previous="Runy-Dark" if g.get_string("color-scheme")=="prefer-dark" else "Runy-Light"
        g.set_string("icon-theme",previous)
        Gio.Settings.sync()
        restart_grid()


def install_icons():
    ICONS.mkdir(exist_ok=True,parents=True)
    digest=hashfile(ROOT/"icons.py")+hashfile(ROOT/"symbolic.json")
    for name in THEMES:
        theme=ICONS/name
        if theme.is_symlink() or (theme.exists() and not (theme/STAMP).is_file()):
            raise ValueError(tr("Сохранена пользовательская тема {name}").format(name=name))
    if all((ICONS/n/STAMP).is_file() and (ICONS/n/STAMP).read_text()==digest for n in THEMES):
        return False
    with tempfile.TemporaryDirectory(dir=ICONS) as tmp:
        tmp=Path(tmp)
        create_themes(tmp)
        for name in THEMES:
            dest=ICONS/name
            (tmp/name/STAMP).write_text(digest)
            if dest.exists():
                dest.rename(tmp/("old-"+name))
            (tmp/name).rename(dest)
    return True


def registry():
    return NitiPluginReg.PluginRegInstallState.new(str(EXT))


def owned_widget(folder):
    # Never interpret an old ownership stamp as permission to change a catalog widget.
    if folder.is_symlink() or (folder/"current/panel.py").exists():
        return False
    stamp = folder/STAMP
    module = folder/"current"/("lib"+folder.name+".so")
    return (stamp.is_file() and not stamp.is_symlink() and module.is_file()
            and not module.is_symlink() and stamp.read_text().strip() == hashfile(module))


def register_widget():
    state=registry()
    module="lib"+ID+".so"
    digest=hashfile(ROOT/module)
    if WIDGET.is_symlink() or (WIDGET.exists() and not owned_widget(WIDGET)):
        raise ValueError(tr("Уже существует другое расширение с тем же именем"))
    if not WIDGET.exists() or state.current_version(ID)!=VERSION:
        EXT.mkdir(exist_ok=True,parents=True,mode=0o700)
        with tempfile.TemporaryDirectory(dir=EXT) as temp:
            content=Path(temp)/"module"
            content.mkdir(mode=0o700)
            shutil.copyfile(ROOT/module,content/module)
            (content/(ID+".manifest")).write_text(f"[Plugin]\nModule={ID}\nSHA256={digest}\n")
            (content/(ID+".plugin")).write_text(
                f"[Plugin]\nModule={ID}\nName=Околица\nVersion={VERSION}\n"
                "Description=Оформление и командное меню\nAuthors=Околица\n")
            state.activate(ID,VERSION,str(content),False)
            (WIDGET/STAMP).write_text(digest)
    if not state.current_is_safe(ID) or hashfile(WIDGET/"current"/module)!=digest:
        raise ValueError(tr("Не пройдена проверка локального виджета Niti"))
    # Only a fresh, explicit manual installation reaches this path.
    if not state.is_consented(ID):
        state.mark_consented(ID)
    if not state.is_enabled(ID):state.set_enabled(ID,True)
    if not state.should_load(ID):
        raise ValueError(tr("Niti отключила виджет. Проверьте журнал панели."))


def binding(text,enabled):
    lines=text.splitlines(keepends=True)
    ours=[line for line in lines if line.strip().endswith(TAG)]
    if len(ours)>1:raise ValueError(tr("Повторяющийся блок меню"))
    if ours:
        if not enabled:
            if str(EXE) not in ours[0]:
                raise ValueError(tr("Команда меню была изменена вручную"))
            return text.replace(ours[0],"",1)
        return text
    if not enabled:return text
    conflict=re.compile(r"^\s*(?:(?:Mod|Super)\+Alt|Alt\+(?:Mod|Super))\+Space\b",re.I|re.M)
    if conflict.search(text):
        raise ValueError(tr("Super + Alt + Space уже используется"))
    match=re.search(r"(?m)^\s*binds[ \t]*\{[ \t]*\n",text)
    if not match:raise ValueError(tr("В binds.kdl нет блока binds"))
    cmd=f'    Mod+Alt+Space repeat=false hotkey-overlay-title="Командное меню Околицы" {{ spawn "{EXE}"; }} {TAG}\n'
    return text[:match.end()]+cmd+text[match.end():]


def updated_panel(data, active, state, migrate=False):
    """Prefer an explicit catalog position. Otherwise take over the old menu slot."""
    obj = json.loads(data)
    zones = obj.get("zones", {})
    keys = ("left", "center", "right")
    placed = any(ID in zones.get(k, []) for k in keys)
    saved = state.get("original_panel")
    inserted = False
    if migrate and placed:
        # The catalog button has its own position, independent of the old menu.
        state.pop("original_panel", None)
    managed = "original_panel" in state
    seen = False
    for key in keys:
        if key not in zones:
            continue
        result = []
        for name in zones[key]:
            if name == OLD_ID and migrate:
                if active and not placed and not seen:
                    result.append(ID)
                    seen = inserted = True
            elif name == ID:
                if not seen and (active or not managed):
                    result.append(ID)
                    seen = True
            else:
                result.append(name)
        zones[key] = result
    if active and not seen:
        state.setdefault("original_panel", data.decode())
        obj.setdefault("zones", zones)
        zones.setdefault("left", ["niti-workspaces", "niti-tasks"]).insert(0, ID)
    elif inserted and not managed:
        # The previous profile has no saved panel. Remove only our new slot on off.
        state["original_panel"] = data.decode()
    elif not active:
        original = state.pop("original_panel", None)
        if original:
            original_obj = json.loads(original)
            if "left" not in original_obj.get("zones", {}) and zones.get("left") == ["niti-workspaces", "niti-tasks"]:
                del zones["left"]
            if not zones and "zones" not in original_obj:
                obj.pop("zones", None)
            if original_obj == obj:
                return original.encode()
    if migrate and placed and saved and json.loads(saved) == obj:
        return saved.encode()
    if obj == json.loads(data):
        return data
    return (json.dumps(obj, ensure_ascii=False, indent=2)+"\n").encode()


def restart_panel():
    if LIVE:
        subprocess.run(["systemctl","--user","restart","niti.service"],check=True,timeout=12)


GRID_UNITS = ("niti.service", "niti-appgrid.service")
GRID_ENV = b"[Service]\nEnvironment=LD_LIBRARY_PATH=%h/.local/share/okolitsa-shell/niti\n"
GRID_FILES = tuple(HOME/".config/systemd/user"/(unit+".d")/"90-okolitsa-grid.conf" for unit in GRID_UNITS)
GRID_LIBS = ("libniti-launcher-1.0.so.0", "libniti-applications-1.0.so.0")


class ProfileChange:
    """One invocation of set/on/off, including the final state file and service restart."""
    def __init__(self, write, undo):
        self.write = write
        self.undo = undo
        self.panel = self.grid = self.restarting = False
        # Run last on failure, after restoring the files used by both services.
        undo.callback(self._recover_services)

    def replace(self, path, before, after):
        if raw(path) != before:
            raise ValueError(tr("Настройки изменились во время проверки. Повторите попытку."))
        if before != after:
            self.write(path, after)
            self.undo.callback(self._restore, path, before, after)

    def _restore(self, path, before, after):
        if not path.is_symlink() and raw(path) == after:
            self.write(path, before)
        else:
            print(tr("Сохранена параллельная правка в {path}").format(path=path), file=sys.stderr)

    def _restart(self):
        if self.grid and LIVE:
            for args in (["daemon-reload"], ["restart", *GRID_UNITS]):
                subprocess.run(["systemctl", "--user", *args], timeout=18, check=True)
        elif self.panel:
            restart_panel()

    def _recover_services(self):
        if self.restarting:
            self._restart()

    def commit(self):
        self.restarting = True
        self._restart()
        self.undo.pop_all()


def restore_link(existed):
    if existed:
        if not EXE.is_symlink() and not EXE.exists():
            EXE.symlink_to(ROOT/"menu.py")
    elif EXE.is_symlink() and EXE.readlink() == ROOT/"menu.py":
        EXE.unlink()


def restore_widget(registered, was_on, existed):
    if not owned_widget(WIDGET):
        return
    if registered.is_consented(ID) and registered.is_enabled(ID) != was_on:
        registered.set_enabled(ID, was_on)
    if not existed and not was_on and registered.current_version(ID) == VERSION:
        registered.remove(ID)


def retire_menu(change):
    # The old ID must leave Niti's extensions directory before a panel restart.
    if not owned_widget(OLD_WIDGET):
        raise ValueError(tr("Не пройдена проверка локального виджета Niti"))
    backup = Path(tempfile.mkdtemp(prefix="previous-menu-", dir=STATE))/OLD_ID
    OLD_WIDGET.rename(backup)
    def restore():
        if not os.path.lexists(OLD_WIDGET):
            backup.rename(OLD_WIDGET)
        else:
            print(tr("Сохранена параллельная правка в {path}").format(path=OLD_WIDGET), file=sys.stderr)
    change.undo.callback(restore)
    change.panel = True


def sync_widget(active, manual, migrate, state, change):
    if not manual:
        # Never enable, grant consent to or uninstall a catalog extension.
        if migrate and (not (WIDGET/"current/panel.py").is_file()
                        or (WIDGET/"current/profile/libokolitsa-menu.so").exists()
                        or not registry().current_is_safe(ID)):
            raise ValueError(tr("Сначала обновите виджет Околицы в Niti."))
        return
    registered = registry()
    exists = WIDGET.exists()
    was_on = registered.is_enabled(ID)
    if exists and not owned_widget(WIDGET):
        raise ValueError(tr("Уже существует другое расширение с тем же именем"))
    if not active and not exists:
        return
    change.undo.callback(restore_widget, registered, was_on, exists)
    if active and not exists:
        register_widget()
        if migrate and not registered.is_enabled(OLD_ID) and EXE.is_symlink():
            registered.set_enabled(ID, False)
        change.panel = True
    elif not active and was_on:
        registered.set_enabled(ID, False)
        state["paused_widget"] = True
        change.panel = True
    elif active and state.pop("paused_widget", False) and not was_on:
        registered.set_enabled(ID, True)
        change.panel = True


def apply_commands(enabled, active, manual, migrate, state, change):
    if EXE.is_symlink() and EXE.readlink()!=ROOT/"menu.py" or EXE.exists() and not EXE.is_symlink():
        raise ValueError(tr("Сохранена прежняя команда {EXE}").format(EXE=EXE))
    links=EXE.is_symlink()
    old_bind=raw(BINDS)
    old_panel=raw(PANEL)
    if not old_bind or not old_panel:
        raise ValueError(tr("Сначала запустите сеанс Niri и настройте панель Niti"))
    new_bind=binding(old_bind.decode(),enabled).encode()
    new_panel=updated_panel(old_panel,active,state,migrate)
    for name,body in [("binds.kdl",old_bind),("panel.json",old_panel)]:
        dst=STATE/("before-menu-"+name)
        if not dst.exists():change.write(dst,body)
    if old_bind!=new_bind:
        with tempfile.TemporaryDirectory(dir=STATE) as temp:
            check=Path(temp)/"niri"
            shutil.copytree(NIRI,check,symlinks=True)
            change.write(check/"binds.kdl",new_bind)
            subprocess.run(["niri","validate","-c",check/"config.kdl"],check=True,
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=8)
    sync_widget(active, manual, migrate, state, change)
    if migrate:
        retire_menu(change)
    if enabled and not links:
        EXE.symlink_to(ROOT/"menu.py")
        change.undo.callback(restore_link, False)
    if raw(BINDS)!=old_bind or raw(PANEL)!=old_panel:
        raise ValueError(tr("Параметры панели изменены параллельно"))
    change.replace(BINDS, old_bind, new_bind)
    change.replace(PANEL, old_panel, new_panel)
    if not enabled and links:
        if LIVE:
            subprocess.run([EXE,"close"],timeout=4,check=False)
        if not EXE.is_symlink() or EXE.readlink()!=ROOT/"menu.py":
            raise ValueError(tr("Сохранена прежняя команда {EXE}").format(EXE=EXE))
        EXE.unlink()
        change.undo.callback(restore_link, True)
    change.panel |= old_panel != new_panel


def grid_status(state):
    active = sum(not path.is_symlink() and raw(path) == GRID_ENV for path in GRID_FILES)
    if state.get("grid_hash") and active == len(GRID_FILES):
        return "legacy"
    if active or state.get("grid_hash"):
        return "mixed"
    return "stock"


def legacy_hashes():
    record = STATE / "install.json"
    files = json.loads(raw(record) or b"{}").get("files", {})
    hashes = []
    for lib in GRID_LIBS:
        path = ROOT/"niti"/lib
        if (lib not in files or path.is_symlink() or not path.is_file()
                or hashfile(path) != files[lib]):
            raise ValueError(tr("Нет проверенной копии прежних библиотек сетки."))
        hashes.append(files[lib])
    return hashes


def plan_grid(enabled):
    """Only called for explicit grid changes or removal of an active legacy profile."""
    files = {}
    for path in GRID_FILES:
        if not enabled and path.is_symlink():
            continue
        body = raw(path)
        if body not in (None, GRID_ENV):
            if enabled:
                raise ValueError(tr("Другие настройки загрузки в {f}").format(f=path))
            continue  # Never remove someone else's drop-in on off/uninstall.
        if enabled or body is not None:
            files[path] = body
    return files, legacy_hashes() if enabled else None


def apply_grid(plan, state, change):
    files, digest = plan
    expected = GRID_ENV if digest is not None else None
    change.grid = state.get("grid_hash") != digest
    for path, before in files.items():
        change.replace(path, before, expected)
        change.grid |= before != expected
    if digest is None:
        state.pop("grid_hash", None)
    else:
        state["grid_hash"] = digest


def configure(previous, parts, state, change):
    now = "icons" in parts
    before = "icons" in previous
    refreshed = False
    if now:
        if not before and LIVE:
            state["icon_before"] = gsettings().get_string("icon-theme")
            change.undo.callback(restore_theme, state["icon_before"])
        refreshed = install_icons()
        update_icons(force=not before)
        if refreshed and before:
            restart_grid()
    elif before:
        change.undo.callback(update_icons, force=True)
        restore_theme(state.get("icon_before","Runy-Light"))
    migrate = owned_widget(OLD_WIDGET)
    if not migrate and (OLD_WIDGET/STAMP).exists():
        raise ValueError(tr("Не пройдена проверка локального виджета Niti"))
    record = json.loads(raw(STATE/"install.json") or b"{}")
    manual = record.get("widget") == "manual" and not (WIDGET/"current/panel.py").is_file()
    active = bool(parts)
    if (migrate or ("commands" in previous) != ("commands" in parts)
            or (record.get("widget") and bool(previous) != active)):
        apply_commands("commands" in parts, active, manual, migrate, state, change)
    change.panel |= now != before or refreshed
    if not now:
        state.pop("icon_before",None)


def uninstall():
    if owned_widget(WIDGET):
        registry().remove(ID)
    for p in (ICONS/name for name in THEMES):
        if p.is_dir() and not p.is_symlink() and (p/STAMP).is_file():
            shutil.rmtree(p)
