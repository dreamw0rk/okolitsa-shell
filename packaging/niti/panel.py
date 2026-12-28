#!/usr/bin/python3
"""User-facing controller for the signed Niti.widget. Never install on import."""
from pathlib import Path
import os
import subprocess
import sys
import threading

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

ROOT = Path(__file__).resolve().parent / "profile"
HOME = Path.home()
RECORD = HOME / ".local/state/okolitsa-shell/install.json"
HELPER = HOME / ".local/bin/okolitsa-shell"
GALLERY = HOME / ".local/share/okolitsa-themes/bin/niri-settings"
PARTS = {
    "panel": "Панель", "shade": "Шторка", "apps": "Меню приложений",
    "calendar": "Календарь", "notifications": "Уведомления", "power": "Питание",
    "widgets": "Виджеты", "overlays": "Экранные индикаторы", "dialogs": "Диалоги",
    "settings": "Настройки Niti", "gtk": "Приложения GTK", "lock": "Блокировка",
    "icons": "Значки Околицы", "commands": "Командное меню",
}


def plan(action, selected=()):
    if action == "apply":
        if not RECORD.is_file() or not HELPER.is_file():
            raise RuntimeError("Сначала установите оформление.")
        return [str(HELPER), "set", *(name for name in PARTS if name in selected)]
    if action not in ("install", "upgrade", "uninstall"):
        raise ValueError(action)
    args = [sys.executable, "-B", str(ROOT / "manage.py"), action]
    if action == "install" and not GALLERY.is_file():
        args.append("--styles-only")
    return args


def button(text, callback, style=None):
    result = Gtk.Button(label=text, hexpand=True)
    if style:
        result.add_css_class(style)
    result.connect("clicked", callback)
    return result


class Panel(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.okolitsa.ShellControl")
        self.busy = False

    def do_activate(self):
        if not self.get_active_window():
            win = Adw.ApplicationWindow(application=self, title="Околица",
                                        default_width=492, default_height=572)
            win.connect("close-request", lambda *_: self.busy)
            view = Adw.ToolbarView()
            view.add_top_bar(Adw.HeaderBar())
            scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                               margin_top=10, margin_bottom=22, margin_start=22, margin_end=22)
            self.box.add_css_class("okolitsa-control")
            self.notice = Gtk.Label(wrap=True, xalign=0, selectable=True)
            self.notice.set_max_width_chars(48)
            scroll.set_child(self.box)
            self.scroll = scroll
            view.set_content(scroll)
            win.set_content(view)
            css = Gtk.CssProvider()
            css.load_from_string("""
                .okolitsa-control button, .okolitsa-control .boxed-list,
                .okolitsa-control .boxed-list > row { border-radius: 6px; }
                .okolitsa-control button { min-height: 32px; }
                .okolitsa-control .version { font: 12px monospace; opacity: .86; }
            """)
            Gtk.StyleContext.add_provider_for_display(win.get_display(), css, 700)
            self.refresh()
        self.get_active_window().present()

    def refresh(self, message=""):
        while child := self.box.get_first_child():
            self.box.remove(child)
        installed = RECORD.is_file()
        version = Gtk.Label(label="NITI   /   ОКОЛИЦА   6.1.0", xalign=0)
        version.add_css_class("version")
        self.box.append(version)
        title = Gtk.Label(label="Оформление установлено" if installed else "Оформление рабочего стола",
                          xalign=0, wrap=True)
        title.add_css_class("title-2")
        self.box.append(title)
        if installed:
            text = "Выберите компоненты. Изменения вступят в силу после нажатия «Применить»."
        else:
            text = ("Командное меню уже доступно. Оформление добавит стили, значки, избранное "
                    "и сочетание Super + Alt + Пробел в ваш профиль. ")
            text += ("Будет обновлено пользовательское окно настроек." if GALLERY.is_file()
                     else "Штатное окно настроек сохранится.")
        detail = Gtk.Label(label=text, xalign=0, wrap=True)
        detail.set_max_width_chars(48)
        self.box.append(detail)
        self.box.append(button("Открыть командное меню", self.menu))
        self.notice.set_text(message)
        self.notice.set_visible(bool(message))
        self.box.append(self.notice)
        if installed:
            selected = set()
            try:
                selected = set(subprocess.check_output([HELPER, "status"], text=True, timeout=4).split())
            except (OSError, subprocess.SubprocessError) as error:
                self.notice.set_text(str(error))
                self.notice.set_visible(True)
            group = Adw.PreferencesGroup()
            self.rows = {}
            for key, title in PARTS.items():
                row = Adw.SwitchRow(title=title, active=key in selected)
                self.rows[key] = row
                group.add(row)
            top = Gtk.Box(spacing=10)
            top.append(button("Обновить", lambda *_: self.confirm("upgrade")))
            top.append(button("Применить", lambda *_: self.confirm("apply"), "suggested-action"))
            self.box.append(top)
            self.box.append(group)
            self.box.append(button("Удалить оформление", lambda *_: self.confirm("uninstall"),
                                   "destructive-action"))
        else:
            self.box.append(button("Установить оформление", lambda *_: self.confirm("install"),
                                   "suggested-action"))
        help_text = Gtk.Label(xalign=0, wrap=True, label=(
            "Перед удалением виджета из Niti удалите здесь оформление, если хотите вернуть "
            "исходный вид рабочего стола. Галерея Omarchy устанавливается отдельно."))
        help_text.add_css_class("dim-label")
        help_text.set_max_width_chars(48)
        self.box.append(help_text)
        self.scroll.get_vadjustment().set_value(0)

    def menu(self, *_):
        try:
            subprocess.Popen([sys.executable, "-I", "-B", ROOT / "menu.py"], cwd=ROOT)
        except OSError as error:
            self.notice.set_text(str(error))
            self.notice.set_visible(True)

    def confirm(self, action):
        if self.busy:
            return
        titles = {"install": "Установить оформление?", "apply": "Применить выбор?",
                  "upgrade": "Обновить установленное оформление?", "uninstall": "Удалить оформление?"}
        verbs = {"install":"Установить", "apply":"Применить", "upgrade":"Обновить", "uninstall":"Удалить"}
        note = {
            "install": "Будут подключены 14 компонентов, включая виджет меню и библиотеки сетки. "
                       "Файлы будут записаны в ваш профиль.",
            "apply": "Компоненты, для которых снят выбор, будут отключены.",
            "upgrade": "Будут обновлены файлы оформления в вашем профиле с сохранением выбора компонентов.",
            "uninstall": "Стили и отдельная кнопка меню будут удалены. Этот виджет управления останется в Niti.",
        }
        dialog = Adw.AlertDialog(heading=titles[action], body=note[action] +
                                " Панель и сетка приложений могут перезапуститься.")
        dialog.add_response("cancel", "Отмена")
        dialog.add_response("go", verbs[action])
        dialog.set_response_appearance("go", Adw.ResponseAppearance.DESTRUCTIVE if action == "uninstall"
                                       else Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", lambda _, answer: self.start(action) if answer == "go" else None)
        dialog.present(self.get_active_window())

    def start(self, action):
        if self.busy:
            return
        selected = [k for k, row in getattr(self, "rows", {}).items() if row.get_active()]
        try:
            args = plan(action, selected)
        except RuntimeError as exc:
            self.refresh(str(exc))
            return
        self.busy = True
        self.box.set_sensitive(False)
        self.notice.set_text("Применяю изменения…")
        self.notice.set_visible(True)
        self.scroll.get_vadjustment().set_value(0)

        def worker():
            try:
                result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                                        env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})
                message = "Готово. Изменения применены." if result.returncode == 0 else (
                    (result.stderr or result.stdout).strip()[-650:] or "Не удалось применить изменения.")
            except (OSError, ValueError) as error:
                message = str(error)
            GLib.idle_add(self.finished, message)
        threading.Thread(target=worker, daemon=True).start()

    def finished(self, message):
        self.busy = False
        self.box.set_sensitive(True)
        self.refresh(message)
        return GLib.SOURCE_REMOVE


if __name__ == "__main__":
    if os.getuid() == 0:
        sys.exit("Запускайте без sudo в сеансе Niri.")
    sys.exit(Panel().run(sys.argv))
