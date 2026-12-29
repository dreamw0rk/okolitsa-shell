#!/usr/bin/env python3
"""Local installation and removal for the Околица profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from okolitsa_i18n import tr
from stock_settings import use_stock
HOME = Path.home()
LOCAL = HOME / ".local"
ROOT = LOCAL / "share/okolitsa-shell"
STATE = LOCAL / "state/okolitsa-shell"
RECORD = STATE / "install.json"
HELPER = LOCAL / "bin/okolitsa-shell"
STYLE = ROOT / "okolitsa-shell.scss"
PAYLOADS = {"okolitsa-shell": HELPER, "okolitsa-shell.scss": STYLE}


UNITS = HOME/".config/systemd/user"
PAYLOADS.update({"settings.css": ROOT/"settings.css", "surface.css": ROOT/"surface.css",
                 "okolitsa-gtk.path": UNITS/"okolitsa-gtk.path", "okolitsa-gtk.service": UNITS/"okolitsa-gtk.service"})
EXTRAS = ("settings.css", "surface.css", "okolitsa-gtk.path", "okolitsa-gtk.service")


ADDITIONS = ("controls.py", "okolitsa_i18n.py", "desktop_commands.py", "focus_timer.py", "applications.py", "menu.py", "desktop.py", "icons.py", "symbolic.json", "libokolitsa-menu.so", "Gtk4LayerShell-1.0.typelib")
EXTRAS = EXTRAS + ADDITIONS
PAYLOADS.update({name: ROOT/name for name in ADDITIONS})


GRIDLIBS = ("libniti-launcher-1.0.so.0", "libniti-applications-1.0.so.0")
# Only upgrades from older releases can own these files. Never install or replace them.
PAYLOADS.update({name: ROOT/"niti"/name for name in GRIDLIBS})


def source(name):
    if name == "controls.py":
        # A single control window serves both the extension and the manual kit.
        for path in (HERE/"packaging/niti/panel.py", HERE/"controls.py"):
            if path.is_file():
                return path
        if HERE.name == "profile":
            return HERE.parent/"panel.py"
    return HERE/name


def monitor(enabled):
    # Tests and staging installs with an isolated HOME never control the live session.
    import pwd
    if str(HOME) != pwd.getpwuid(os.getuid()).pw_dir or not os.getenv("XDG_RUNTIME_DIR"):
        return
    subprocess.run(["systemctl","--user","daemon-reload"],check=True)
    subprocess.run(["systemctl","--user","enable" if enabled else "disable","--now","okolitsa-gtk.path"],check=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def replace(path, body, mode=0o600):
    if path.is_symlink():
        sys.exit(tr("Отказ от замены ссылки {path}").format(path=path))
    if path.is_file() and path.read_bytes()==body and (path.stat().st_mode & 0o777)==mode:
        return
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(body)
    os.chmod(tmp.name, mode)
    os.replace(tmp.name, path)


def require_arch(header, name):
    """ELFCLASS64, little endian, native e_machine."""
    machine = os.uname().machine
    expected = {"aarch64": 183, "x86_64": 62}.get(machine)
    if (not expected or len(header) < 20 or header[:6] != b"\x7fELF\x02\x01"
            or int.from_bytes(header[18:20], "little") != expected):
        raise SystemExit(tr("Файл {name} не подходит для {machine}. Проверьте архитектуру архива.").format(name=name, machine=machine))


def run():
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["install", "upgrade", "uninstall"])
    cli.add_argument("--styles-only", action="store_true", help="Compatibility flag. System Settings is now the default.")
    args = cli.parse_args()
    if os.getuid() == 0:
        sys.exit(tr("Запускайте без sudo в сеансе Niri"))
    os.umask(0o077)
    record = json.loads(RECORD.read_text()) if RECORD.exists() else {}
    for name, sha in record.get("files", {}).items():
        if name == "niri-settings":
            continue  # Retire separately, only when the previous checksum still matches.
        path = PAYLOADS[name]
        if path.is_symlink() or digest(path) != sha:
            sys.exit(tr("Сохранены ручные изменения в {path}. Проверьте файл перед продолжением.").format(path=path))
    with use_stock(record.get("files", {}).get("niri-settings")) as retired:
        apply_profile(args.action, record)
    if retired:
        print(tr("Прежние файлы настроек сохранены. Закройте «Настройки» через Ctrl+Q и откройте снова."))


def apply_profile(action, record):
    if action == "uninstall":
        if not record:
            sys.exit(tr("Нет записи об установке"))
        if "okolitsa-gtk.path" in record["files"]:
            monitor(False)
        subprocess.run([HELPER, "off"], check=True)
        if "desktop.py" in record["files"]:
            sys.dont_write_bytecode = True
            sys.path.insert(0, str(ROOT))
            import desktop
            desktop.uninstall()
        for name in (*EXTRAS, *GRIDLIBS):
            if name in record["files"]: PAYLOADS[name].unlink()
        if "okolitsa-gtk.path" in record["files"] and os.getenv("XDG_RUNTIME_DIR"):
            import pwd
            if str(HOME)==pwd.getpwuid(os.getuid()).pw_dir:
                subprocess.run(["systemctl","--user","daemon-reload"],check=False)
        HELPER.unlink()
        STYLE.unlink()
        RECORD.unlink()
        print(tr("Оформление отключено. Резервная копия сохранена."))
        return
    updating = action == "upgrade"
    if updating:
        if not record or not {"okolitsa-shell", "okolitsa-shell.scss"} <= record["files"].keys():
            sys.exit(tr("Отсутствует установленная версия"))
    elif record:
        sys.exit(tr("Уже установлено. Для включения выполните ~/.local/bin/okolitsa-shell on"))
    names = [name for name in PAYLOADS if name not in GRIDLIBS]
    if any(not source(name).is_file() for name in names):
        sys.exit(tr("Распакуйте полный комплект Околицы."))
    with (HERE/"libokolitsa-menu.so").open("rb") as f:
        require_arch(f.read(20), "libokolitsa-menu.so")
    if any(p.is_symlink() for p in [HELPER, STYLE, RECORD]):
        sys.exit(tr("Проверьте символические ссылки в целевых путях"))
    for path in (HELPER, STYLE):
        if not updating and path.exists():
            sys.exit(tr("Уже существует {path}").format(path=path))
    for key in EXTRAS:
        if PAYLOADS[key].is_symlink() or (PAYLOADS[key].exists() and key not in record.get("files", {})):
            sys.exit(tr("Существующий файл {file}").format(file=PAYLOADS[key]))
    if updating:
        old = {p: p.read_bytes() if p.exists() else None for p in (PAYLOADS[n] for n in names)}
        before = subprocess.check_output([HELPER, "status"], text=True).strip().split()
        if before == ["off"]:
            before = []
        enabled = list(before)
        if before and record.get("version", 1) == 1:
            enabled.extend(["calendar", "notifications", "power"])
        if before and record.get("version", 1) < 3:
            enabled.extend(["widgets","overlays","dialogs","settings","gtk","lock"])
        if before and record.get("version", 1) < 5:
            enabled.extend(["icons","commands"])
    try:
        for key in EXTRAS:
            replace(PAYLOADS[key], source(key).read_bytes(), 0o700 if key == "menu.py" else 0o600)
        replace(HELPER, (HERE/HELPER.name).read_bytes(), 0o700)
        replace(STYLE, (HERE/STYLE.name).read_bytes())
        subprocess.run([HELPER, "set", *enabled] if updating else [HELPER, "on"], check=True)
        monitor(True)
        files = {k: digest(PAYLOADS[k]) for k in names}
        # Keep ownership for uninstall and explicit rollback, never adopt stray libraries.
        for name in GRIDLIBS:
            if name in record.get("files", {}):
                files[name] = record["files"][name]
        record = {"version": 8, "files": files}
        replace(RECORD, json.dumps(record, indent=2).encode())
    except Exception:
        if updating:
            # Restore the previous selection with a helper that knows the new markers.
            if STYLE.is_file() and HELPER.is_file():
                replace(STYLE, old[STYLE])
                subprocess.run([HELPER, "set", *before], check=False)
            for path, body in old.items():
                if body is None:
                    path.unlink(missing_ok=True)
                else:
                    replace(path, body, 0o700 if path in (HELPER,ROOT/"menu.py") else 0o600)
            raise
        if HELPER.is_file() and STYLE.is_file():
            subprocess.run([HELPER, "off"], check=False)
        for p in (HELPER, STYLE, *(PAYLOADS[n] for n in EXTRAS)):
            p.unlink(missing_ok=True)
        raise
    print(tr("Околица обновлена") if updating else tr("Околица включена"))


if __name__ == "__main__":
    run()
