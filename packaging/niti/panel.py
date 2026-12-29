#!/usr/bin/python3
"""User-facing controller for the signed Niti.widget. Never install on import."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import threading

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

HERE = Path(__file__).resolve()
CONTROLS_ONLY = HERE.name == "controls.py"
ROOT = HERE.parent if CONTROLS_ONLY else HERE.parent / "profile"
if not CONTROLS_ONLY and not ROOT.is_dir():
    ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import okolitsa_i18n as locale_ui
from okolitsa_i18n import tr
HOME = Path.home()
RECORD = HOME / ".local/state/okolitsa-shell/install.json"
HELPER = HOME / ".local/bin/okolitsa-shell"
PARTS = {
    "panel": "Панель", "shade": "Шторка", "apps": "Меню приложений",
    "calendar": "Календарь", "notifications": "Уведомления", "power": "Питание",
    "widgets": "Виджеты", "overlays": "Экранные индикаторы", "dialogs": "Диалоги",
    "settings": "Настройки Niti", "gtk": "Приложения GTK", "lock": "Блокировка",
    "icons": "Значки Околицы", "commands": "Командное меню",
}


def plan(action, selected=()):
    if action in ("stock", "legacy"):
        return [str(HELPER), "grid", action]
    if action == "apply":
        if not RECORD.is_file() or not HELPER.is_file():
            raise RuntimeError(tr("Сначала установите оформление."))
        return [str(HELPER), "set", *(name for name in PARTS if name in selected)]
    if action not in ("install", "upgrade", "uninstall"):
        raise ValueError(action)
    if CONTROLS_ONLY:
        raise RuntimeError(tr("Сначала установите оформление."))
    return [sys.executable, "-B", str(ROOT / "manage.py"), action]


def button(text, callback, style=None):
    result = Gtk.Button(label=text, hexpand=True)
    if style:
        result.add_css_class(style)
    result.connect("clicked", callback)
    return result


def palette_css():
    """Use the resolved session colors within this window only."""
    try:
        text = (HOME/".config/niti-vala/colors.scss").read_text()
    except (OSError, UnicodeError):
        return ""
    colors = dict(re.findall(r"^\$(\w+):\s*(#[0-9a-fA-F]{6});", text, re.M))
    pairs = {"window": ("surface","on_surface"), "headerbar": ("surface","on_surface"),
             "card": ("surface_container","on_surface"), "accent": ("primary","on_primary"),
             "dialog": ("surface_container","on_surface"), "popover": ("surface_container","on_surface")}
    rules = []
    for name, (bg, fg) in pairs.items():
        if bg in colors and fg in colors:
            rules.append(f"--{name}-bg-color: {colors[bg]}; --{name}-fg-color: {colors[fg]};")
    return "window.okolitsa-prefs {" + "".join(rules) + "}"


class Panel(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.okolitsa.Profile" if CONTROLS_ONLY else "org.okolitsa.ShellControl")
        self.busy = False

    def do_activate(self):
        if not self.get_active_window():
            win = Adw.ApplicationWindow(application=self, title=tr("Околица"),
                                        default_width=492, default_height=572)
            win.add_css_class("okolitsa-prefs")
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
            css.load_from_string(palette_css() + """
                .okolitsa-control button, .okolitsa-control .boxed-list,
                .okolitsa-control .boxed-list > row { border-radius: 6px; }
                .okolitsa-control button { min-height: 32px; }
                .okolitsa-control button, .okolitsa-control .title { font-weight: 500; }
                .okolitsa-control switch { border-radius: 6px; }
                .okolitsa-control switch slider { border-radius: 4px; }
                .okolitsa-control .version { font: 12px monospace; opacity: .86; }
            """)
            Gtk.StyleContext.add_provider_for_display(win.get_display(), css, 700)
            self.refresh()
        self.get_active_window().present()

    def change_language(self, row, _):
        value = locale_ui.CHOICES[row.get_selected()]
        if value == locale_ui.choice():
            return
        pending = {k: v.get_active() for k, v in getattr(self, "rows", {}).items()}
        try:
            locale_ui.save(value)
        except OSError as error:
            row.set_selected(locale_ui.CHOICES.index(locale_ui.choice()))
            self.notice.set_text(f"{tr('Не удалось сохранить язык')}: {error}")
            self.notice.set_visible(True)
            return
        self.refresh()
        for key, active in pending.items():
            if key in self.rows:
                self.rows[key].set_active(active)

    def refresh(self, message=""):
        locale_ui.reload_language()
        self.get_active_window().set_title(tr("Околица"))
        while child := self.box.get_first_child():
            self.box.remove(child)
        installed = RECORD.is_file()
        version = Gtk.Label(label=tr("NITI   /   ОКОЛИЦА   6.3.0"), xalign=0)
        version.add_css_class("version")
        self.box.append(version)
        title = Gtk.Label(label=tr("Оформление установлено") if installed else tr("Оформление рабочего стола"),
                          xalign=0, wrap=True)
        title.add_css_class("title-2")
        self.box.append(title)
        if installed:
            text = tr("Выберите компоненты. Изменения вступят в силу после нажатия «Применить».")
        else:
            text = tr("Оформление добавит стили, значки и сочетание Super + Alt + Пробел. Сетка и поиск останутся штатными. ")
            text += tr("Штатное окно настроек сохранится.")
        detail = Gtk.Label(label=text, xalign=0, wrap=True)
        detail.set_max_width_chars(48)
        self.box.append(detail)
        language_group = Adw.PreferencesGroup()
        self.language_row = Adw.ComboRow(title=tr("Язык интерфейса"),
                                         model=Gtk.StringList.new(locale_ui.names()))
        self.language_row.set_selected(locale_ui.CHOICES.index(locale_ui.choice()))
        self.language_row.connect("notify::selected", self.change_language)
        language_group.add(self.language_row)
        self.box.append(language_group)
        self.box.append(button(tr("Открыть командное меню"), self.menu))
        self.notice.set_text(message)
        self.notice.set_visible(bool(message))
        self.box.append(self.notice)
        if installed:
            selected = set()
            current = retained = False
            try:
                record = json.loads(RECORD.read_text())
                current = record.get("version", 0) >= 7
                retained = "libniti-launcher-1.0.so.0" in record["files"]
                selected = set(subprocess.check_output([HELPER, "status"], text=True, timeout=4).split())
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                self.notice.set_text(str(error))
                self.notice.set_visible(True)
            group = Adw.PreferencesGroup()
            self.rows = {}
            for key, title in PARTS.items():
                row = Adw.SwitchRow(title=tr(title), active=key in selected)
                if key == "apps":
                    row.set_subtitle(tr("Только оформление поиска и сетки.") if current else
                                     tr("Обновите профиль, чтобы управлять сеткой отдельно."))
                    row.set_sensitive(current)
                if key == "settings":
                    row.set_subtitle(tr("Стиль штатного окна «Утро». Перезапустите «Настройки» после изменения."))
                if key == "commands":
                    row.set_subtitle(tr("Левый клик и Super + Alt + Пробел открывают меню. Правый клик или Shift+F10 — настройки."))
                self.rows[key] = row
                group.add(row)
            top = Gtk.Box(spacing=10)
            if not CONTROLS_ONLY:
                top.append(button(tr("Обновить"), lambda *_: self.confirm("upgrade")))
            top.append(button(tr("Применить"), lambda *_: self.confirm("apply"), "suggested-action"))
            self.box.append(top)
            self.box.append(group)
            if current and retained:
                self.grid_controls()
            if not CONTROLS_ONLY:
                self.box.append(button(tr("Удалить оформление"), lambda *_: self.confirm("uninstall"),
                                       "destructive-action"))
        elif not CONTROLS_ONLY:
            self.box.append(button(tr("Установить оформление"), lambda *_: self.confirm("install"),
                                   "suggested-action"))
        help_text = Gtk.Label(xalign=0, wrap=True, label=(
            tr("Перед удалением виджета из Niti удалите здесь оформление, если хотите вернуть исходный вид рабочего стола. Галерея Omarchy устанавливается отдельно.")))
        help_text.add_css_class("dim-label")
        help_text.set_max_width_chars(48)
        if not CONTROLS_ONLY:
            self.box.append(help_text)
        self.scroll.get_vadjustment().set_value(0)

    def grid_controls(self):
        try:
            mode = subprocess.check_output([HELPER, "grid", "status"], text=True, timeout=4).strip()
        except (OSError, subprocess.SubprocessError) as error:
            self.notice.set_text(str(error))
            self.notice.set_visible(True)
            return
        title = {"stock": tr("Штатная сетка Niti"), "legacy": tr("Прежняя сетка Околицы")}
        group = Adw.PreferencesGroup(title=tr("Совместимость с предыдущей версией"))
        row = Adw.ActionRow(title=title.get(mode, tr("Настройки служб расходятся")))
        target = "legacy" if mode == "stock" else "stock"
        label = tr("Вернуть прежнюю") if target == "legacy" else tr("Перейти на штатную")
        action = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
        action.connect("clicked", lambda *_: self.confirm(target))
        row.add_suffix(action)
        group.add(row)
        self.box.append(group)

    def menu(self, *_):
        try:
            subprocess.Popen([sys.executable, "-I", "-B", ROOT / "menu.py"], cwd=ROOT)
        except OSError as error:
            self.notice.set_text(str(error))
            self.notice.set_visible(True)

    def confirm(self, action):
        if self.busy:
            return
        titles = {"install": tr("Установить оформление?"), "apply": tr("Применить выбор?"),
                  "stock": tr("Перейти на штатную сетку Niti?"), "legacy": tr("Вернуть прежнюю сетку?"),
                  "upgrade": tr("Обновить установленное оформление?"), "uninstall": tr("Удалить оформление?")}
        verbs = {"install":tr("Установить"), "apply":tr("Применить"), "upgrade":tr("Обновить"), "uninstall":tr("Удалить")}
        verbs.update(stock=tr("Перейти на штатную"), legacy=tr("Вернуть прежнюю"))
        note = {
            "install": tr("Будут подключены 14 компонентов. Библиотеки Niti останутся штатными."),
            "stock": tr("Избранное и папки сохранятся. Отдельная полоса избранного и Ctrl+D в сетке могут исчезнуть. Прежние библиотеки останутся в профиле для возврата."),
            "legacy": tr("Панель и сетка снова загрузят сохранённые библиотеки Околицы. Они могут быть несовместимы с обновлённой Niti."),
            "apply": tr("Компоненты, для которых снят выбор, будут отключены."),
            "upgrade": tr("Выбор компонентов сохранится. Вместо двух кнопок останется один виджет Околицы."),
            "uninstall": tr("Стили и сочетание клавиш будут удалены. Виджет останется в Niti и откроет управление по клику."),
        }
        if action in ("install", "upgrade", "uninstall"):
            from stock_settings import owned_entries
            if any(owned_entries()):
                note[action] += tr(" Ярлыки прежних настроек Околицы будут сохранены в резервной копии. Закройте «Настройки» через Ctrl+Q и откройте снова.")
        dialog = Adw.AlertDialog(heading=titles[action], body=note[action] +
                                tr(" Панель и сетка приложений могут перезапуститься."))
        dialog.add_response("cancel", tr("Отмена"))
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
        self.notice.set_text(tr("Применяю изменения…"))
        self.notice.set_visible(True)
        self.scroll.get_vadjustment().set_value(0)

        def worker():
            try:
                result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                                        env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})
                message = tr("Готово. Изменения применены.") if result.returncode == 0 else (
                    (result.stderr or result.stdout).strip()[-650:] or tr("Не удалось применить изменения."))
            except (OSError, ValueError) as error:
                message = str(error)
            pending = selected if action in ("stock", "legacy") else None
            GLib.idle_add(self.finished, message, pending)
        threading.Thread(target=worker, daemon=True).start()

    def finished(self, message, pending=None):
        self.busy = False
        self.box.set_sensitive(True)
        self.refresh(message)
        if pending is not None:
            for key, row in self.rows.items():
                row.set_active(key in pending)
        return GLib.SOURCE_REMOVE


if __name__ == "__main__":
    if os.getuid() == 0:
        sys.exit(tr("Запускайте без sudo в сеансе Niri."))
    sys.exit(Panel().run(sys.argv))
