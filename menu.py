#!/usr/bin/python3
"""Околица — keyboard-first command menu. All routes and executables are explicit."""
import ctypes
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from dataclasses import dataclass

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from icons import PATHS, svg
os.environ["GI_TYPELIB_PATH"] = str(ROOT) + (":" + os.environ["GI_TYPELIB_PATH"] if os.environ.get("GI_TYPELIB_PATH") else "")
ctypes.CDLL("libgtk4-layer-shell.so.0", mode=ctypes.RTLD_GLOBAL)
import gi
gi.require_version("Gtk","4.0")
gi.require_version("Gdk","4.0")
gi.require_version("Gtk4LayerShell","1.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, GdkPixbuf, Gtk4LayerShell as Layer
import applications
import okolitsa_i18n as locale_ui
from okolitsa_i18n import tr

CATALOG = HOME/".local/share/okolitsa-themes/catalog.json"
THEME = HOME/".local/bin/okolitsa-theme"
THEME_KEY = HOME/".config/yantar/config.json"
STYLE = HOME/".config/niti-vala/styles/main.scss"
LABELS = {"home":"Околица", "apps":"Приложения", "windows":"Окна", "style":"Оформление",
          "themes":"Темы", "shots":"Снимки экрана", "settings":"Настройки", "tools":"Инструменты",
          "system":"Система", "language":"Язык интерфейса", "takt":"Такт"}
SETTINGS = [
 ("net","Сеть","wifi","wifi ethernet vpn интернет"),("bluetooth","Bluetooth","bluetooth","устройства"),
 ("notifications","Уведомления","bell","баннеры звук"),("appearance","Внешний вид","palette","шрифты цвета"),
 ("wallpapers","Обои","image","фон"),("displays","Дисплеи","display","мониторы разрешение масштаб retina"),
 ("nightlight","Ночной свет","moon","температура"),("audio","Звук","volume","громкость микрофон"),
 ("power","Питание","power","энергосбережение сон"),("powermenu","Меню питания","power","выключение"),
 ("keyboard","Клавиатура","keys","раскладка ввод сочетания"),("default-apps","Приложения по умолчанию","apps","программы"),
 ("online-accounts","Сетевые учётные записи","users","аккаунты"),("users","Пользователи","users","пароль вход"),
 ("layouts","Макеты окон","windows","раскладки"),("settings","Менеджер окон","windows","niri рамки"),
 ("vala-wip","Рабочий стол","grid","панель док"),("vala-wip-quickcenter","Быстрое меню","sliders","шторка"),
 ("luch","Луч","signal","трансляция"),("printer","Печать и сканы","print","принтер"),
 ("extensions","Расширения","package","плагин околица иконки значки"),("search","Поиск","search","поисковики"),
 ("sharing","Общий доступ","connections","общие папки"),("diag","Диагностика","monitor","состояние"),
 ("about","О системе","info","версия ядро alt")]
NIRI_PAGES = {"net","appearance","wallpapers","nightlight","powermenu","default-apps","users","layouts","settings"}
def page_id(key):
    if key in ("about","displays"):
        return key
    return ("tuner-niri-" if key in NIRI_PAGES else "tuner-niti-") + key


def read_json(file):
    try:
        return json.loads(file.read_text())
    except (OSError,ValueError):
        return {}


def read_colors():
    values = dict(surface="#f6fafe", on_surface="#171c1f", primary="#1b6585", on_primary="#ffffff")
    try:
        values.update(re.findall(r"^\$(\w+):\s*(#[\da-fA-F]{6});", (HOME/".config/niti-vala/colors.scss").read_text(), re.M))
    except OSError:
        pass
    return values


def mix(fg, bg, fraction):
    return "#" + "".join(f"{round(a*fraction+b*(1-fraction)):02x}" for a,b in zip(bytes.fromhex(fg[1:]),bytes.fromhex(bg[1:])))


def command(*args):
    return subprocess.check_output(args,timeout=3,text=True,stderr=subprocess.DEVNULL).strip()


def launch(*argv):
    subprocess.run(["niri","msg","action","spawn","--",*map(str,argv)],check=True,timeout=3,
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


def settings_route(key):
    launch(HOME/".local/share/okolitsa-themes/bin/niri-settings" if (HOME/".local/share/okolitsa-themes/bin/niri-settings").exists() else "niri-settings")
    if key:
        command("nitisetctl","ui","open",page_id(key))
    # GTK reuses an existing window. Presenting it via DBus may leave it on a
    # different workspace when the caller is a layer surface.
    for attempt in range(25):
        win=next((w for w in live_windows() if w.get("app_id")=="org.plafon.NitiSettings"),None)
        if win:
            command("niri","msg","action","focus-window","--id",str(win["id"]))
            return
        time.sleep(.075)


def live_windows():
    try:
        return json.loads(command("niri","msg","-j","windows"))
    except (ValueError, OSError, subprocess.SubprocessError):
        return []


@dataclass
class Row:
    title: str
    icon: str
    kind: str
    value: object
    hint: str = ""
    keywords: str = ""
    section: str = ""


def area(key,icon,words):
    return Row(tr(LABELS[key]),icon,"open",key,"",words)


def overlay(title,icon,target,hint="",words=""):
    return Row(title,icon,"popup",target,hint,words)


def build_lists():
    pages = {k:[] for k in LABELS}
    pages["home"]=[
        area("apps","apps","запуск программы applications launch"),
        area("windows","windows","рабочие столы окна window workspaces"),
        area("style","palette","темы обои стиль style themes"),
        area("settings","settings","параметры settings setup"),
        area("shots","camera","скриншот screenshot capture"),
        area("tools","terminal","tools обновления install управление"),
        overlay(tr("Горячие клавиши"),"keys","Hotkeys","Super ⇧ /","подсказки shortcuts hotkeys"),
        area("system","power","система питание выход system power")]
    pages["apps"]=[overlay(tr("Сетка приложений"),"apps","AppGrid","Super G","grid"),
                   overlay(tr("Глобальный поиск"),"search","Launcher","Super D","поиск файлов search")]
    apps=applications.catalogue()
    pins=applications.pinned()
    takt = applications.takt_command()
    if takt:
        native = len(takt) == 1
        pages["home"].insert(1, Row(tr("Такт"), "metronome", "takt", (),
                                    "Super P" if native else "Flatpak", "takt ting"))
        actions = [
            ("Поиск в лаунчере", "search", "launcher search"),
            ("Черновик", "notes", "notes scratchpad заметки"),
            ("Беседа", "chat", "chat ai ассистент"),
            ("Переводчик", "translate", "translate перевод"),
            ("Символы", "emoji", "emoji эмодзи"),
            ("Настройки лаунчера", "settings", "preferences"),
        ]
        if native:
            actions.extend([("Буфер", "clipboard", "clipboard"),
                            ("Расписание", "calendar", "schedule")])
        # These IDs stay internal. Only the localized names are searchable.
        pages["takt"] = [Row(tr(name), "smile" if arg == "emoji" else arg, "tool", (arg,), "", words)
                         for name, arg, words in actions]
    else:
        del pages["takt"]
    for app in apps:
        did=app.get_id()
        hint={"kitty.desktop":"Super ↵","org.gnome.Nautilus.desktop":"Super E"}.get(did,"")
        if applications.key(app) in pins:hint=("★  "+hint).strip()
        pages["apps"].append(Row(applications.title(app),"apps","launch",app,hint,
                                 applications.key(app)+" "+app.get_display_name()+" "+(app.get_executable() or "")))
    pages["windows"]=[Row(tr("Обзор рабочих столов"),"grid","niri","open-overview","","overview"),
                      overlay(tr("Переключатель окон"),"switch","AppSwitcher","Alt Tab","switch")]
    for w in sorted(live_windows(),key=lambda w:w["workspace_id"] or 0):
        pages["windows"].append(Row(w["title"] or w["app_id"] or tr("Окно"),"windows","focus",int(w["id"]),w["app_id"] or ""))
    pages["style"]=[
        area("themes","palette","цвета colors темы themes"),
        Row(tr("Следующие обои"),"right","wall","next","","сменить фон next background"),
        Row(tr("Предыдущие обои"),"left","wall","prev","","previous background"),
        Row(tr("Выбрать обои"),"image","settings","wallpapers","","wallpaper"),
        Row(tr("Внешний вид и шрифты"),"settings","settings","appearance","","fonts стиль"),
        Row(tr("Настроить Околицу"),"sliders","settings","extensions","","панель иконки расширения plugin")]
    selected=read_json(THEME_KEY).get("theme")
    catalog=read_json(CATALOG)
    for key, data in catalog.items():
        if not key.startswith("omarchy-") and key!="00-okolitsa":
            continue
        pages["themes"].append(Row(data["name"],"palette","theme",key,"✓" if key==selected else "",
                                   "theme тема "+key))
    if not pages["themes"]:
        pages["style"].pop(0)
    if not selected or not selected.startswith("omarchy-"):
        pages["style"]=[r for r in pages["style"] if r.kind!="wall"]
    elif len(catalog.get(selected,{}).get("wallpapers",[])) < 2:
        pages["style"]=[r for r in pages["style"] if r.kind!="wall"]
    pages["shots"]=[Row(tr("Выбрать область"),"camera","niri","screenshot","Print","скриншот область"),
                    Row(tr("Весь экран"),"display","niri","screenshot-screen","Ctrl Print","скриншот весь экран"),
                    Row(tr("Активное окно"),"windows","niri","screenshot-window","Alt Print","скриншот окно")]
    pages["settings"]=[Row(tr(title),icon,"settings",key,"",key+" "+terms) for key,title,icon,terms in SETTINGS]
    pages["settings"].insert(0, area("language", "settings", "language locale язык интерфейса"))
    preference = locale_ui.choice()
    pages["language"] = [Row(title, "settings", "language", key, "✓" if key == preference else "")
                         for key, title in zip(locale_ui.CHOICES, locale_ui.names())]
    by_id={a.get_id():a for a in apps}
    for did,label,icon in [
        ("kitty.desktop",tr("Открыть терминал"),"terminal"),("org.gnome.Nautilus.desktop",tr("Файлы"),"folder"),
        ("org.plafon.Porog.desktop",tr("Магазин приложений"),"door"),("org.plafonlinux.AtomicBooster.desktop","Atomic Booster","rocket"),
        ("org.plafon.Sunduk.desktop",tr("Сундук"),"archive"),("btop.desktop",tr("Монитор ресурсов"),"monitor")]:
        if did in by_id:
            pages["tools"].append(Row(label,icon,"launch",by_id[did],keywords=did))
    pages["tools"].append(Row(tr("Обновления системы"),"update","updates",None,keywords="update обновить"))
    pages["system"]=[overlay(tr("Быстрые настройки"),"sliders","QuickCenter","","шторка"),
                     overlay(tr("Календарь"),"calendar","Calendar","","calendar date"),
                     Row(tr("О системе"),"info","settings","about"),
                     Row(tr("Диагностика"),"monitor","settings","diag"),
                     Row(tr("Заблокировать экран"),"lock","lock",None,"Super L","lock"),
                     overlay(tr("Питание и выход"),"power","QuickCenterPower","Super ⇧ ⌫","выключение перезагрузка reboot shutdown")]
    for section,rows in pages.items():
        for item in rows:
            item.section=section

    return pages


def normal(text):
    return " ".join(text.casefold().replace("ё","е").replace("-"," ").split())


def tool_query(term):
    prefix, separator, rest = term.partition(" ")
    return rest if separator and prefix in ("takt", "такт") else term


def can_enter(entry, state):
    """Leave Right available for moving the caret or extending a selection."""
    edit = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK | Gdk.ModifierType.ALT_MASK
    return (not (state & edit) and not entry.get_selection_bounds()
            and entry.get_position() == len(entry.get_text()))


def matches(pages, section, query):
    q=normal(query)
    if not q:
        return pages[section]
    layout=str.maketrans('qwertyuiop[]asdfghjkl;\'zxcvbnm,.', 'йцукенгшщзхъфывапролджэячсмитьбю')
    reverse={v:k for k,v in layout.items()}
    words=(q,q.translate(layout),q.translate(reverse))
    found=[]
    used=set()
    groups=pages.values() if section=="home" else [pages[section]]
    for items in groups:
        for item in items:
            titles = [normal(item.title)]
            if item.kind not in ("focus", "launch", "theme") or (
                item.kind == "launch" and item.value.get_id() in applications.TITLES
            ):
                titles.extend(map(normal, locale_ui.ALIASES.get(item.title, [])))
            key=(item.kind,str(item.value.get_id() if item.kind=="launch" else item.value))
            if key in used:continue
            if item.kind == "settings" and item.value == "wallpapers":
                titles.append("wallpaper")
            all_text=" ".join(titles)+" "+normal(item.keywords)
            for n,term in enumerate(words):
                # A bare product name should still find a single launcher.
                # A qualified query such as "takt notes" scopes the search.
                term = tool_query(term) if item.kind == "tool" else term
                if not term or not all(w in all_text for w in term.split()):continue
                rank=min(0 if title==term else 1 if title.startswith(term) else 2 if term in title else 3 for title in titles)
                found.append((rank+4*(n>0),item))
                used.add(key)
                break
    return [item for score,item in sorted(found,key=lambda pair:pair[0])]


def dispatch(row):
    if row.kind in ("takt", "tool"):
        target = applications.takt_command()
        if not target:
            raise ValueError(tr("Команда недоступна"))
        return launch(*target, *row.value)
    if row.kind=="launch":
        if row.value.get_id()=="org.plafon.NitiSettings.desktop":
            return settings_route(None)
        path=row.value.get_filename()
        if path:
            launch("gio","launch",path)
        else:
            row.value.launch([],None)
    elif row.kind=="settings":settings_route(row.value)
    elif row.kind=="theme":launch(THEME,"set",row.value)
    elif row.kind=="wall":launch(THEME,row.value)
    elif row.kind=="popup":command("niti","--open-window",row.value)
    elif row.kind=="focus":command("niri","msg","action","focus-window","--id",str(row.value))
    elif row.kind=="updates":command("niti","--toggle-popover","systeminfo")
    elif row.kind=="lock":launch("seni-lockscreen")
    elif row.kind=="niri":command("niri","msg","action",row.value)
    else:raise ValueError(row.kind)


def icon(shape,tone,size=19):
    loader=GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.set_size(size*3,size*3)
    loader.write(svg(shape,tone).encode())
    loader.close()
    buf=loader.get_pixbuf()
    paint=Gdk.MemoryTexture.new(buf.get_width(),buf.get_height(),Gdk.MemoryFormat.R8G8B8A8,
                                buf.read_pixel_bytes(),buf.get_rowstride())
    view=Gtk.Image.new_from_paintable(paint)
    view.set_pixel_size(size)
    return view


def theme_css(colors):
    fg,bg,acc=(colors[k] for k in ("on_surface","surface","primary"))
    return f"""
    window.ok-palette {{background: rgba(4,10,20,.32); color:{fg};font-family:Inter,sans-serif;}}
    .ok-palette .command-box {{background:{bg}; border:1px solid {acc};border-radius:6px;
       box-shadow:0 9px 26px rgba(0,0,0,.18);padding:0;}}
    .ok-palette .search {{padding:10px 16px;border-bottom:1px solid {mix(fg,bg,.14)};}}
    .ok-palette entry, .ok-palette entry:focus-within {{background:transparent;box-shadow:none;
       outline:none;border:none; padding:0;min-height:34px; font-size:11.5pt;color:{fg};caret-color:{acc};}}
    .ok-palette entry placeholder {{color:{mix(fg,bg,.86)};opacity:1;}}
    .ok-palette entry selection {{background:{acc};color:{colors["on_primary"]};}}
    .ok-palette .nav {{border:none;box-shadow:none;min-width:28px;min-height:28px;padding:1px;
       background:transparent;border-radius:5px;}}
    .ok-palette .nav:hover {{background:{mix(acc,bg,.14)};}}
    .ok-palette list {{background:transparent;padding:6px;}}
    .ok-palette row {{color:{fg};padding:0 13px;min-height:42px;border-radius:5px;border:none;
       outline:0;box-shadow:none;font-size:11pt;font-weight:400;}}
    .ok-palette row:hover {{background:{mix(fg,bg,.075)};}}
    .ok-palette row:selected, .ok-palette row:selected:hover {{color:{fg};background:{mix(acc,bg,.175)};
       box-shadow:inset 0 0 0 1px {mix(acc,bg,.4)};font-weight:500;}}
    .ok-palette .hint, .ok-palette .foot, .ok-palette .location {{
       font-family:"FiraCode Nerd Font Mono","Fira Code",monospace;
       font-size:9pt;font-weight:400;color:{mix(fg,bg,.85)};}}
    .ok-palette .location {{color:{mix(acc,fg,.33)};font-weight:500;}}
    .ok-palette .foot {{border-top:1px solid {mix(fg,bg,.14)};padding:10px 18px;}}
    .ok-palette .empty {{padding:20px 8px;color:{fg};font-size:10.5pt;}}
    .ok-palette button:focus-visible {{outline:2px solid {acc};outline-offset:-2px;}}
    .ok-palette .hint {{font-size:9.5pt;}}
    .ok-palette .chip {{border-radius:50%;min-width:10px;min-height:10px;}}
    .ok-palette scrolledwindow, .ok-palette viewport {{background:transparent;border:none;}}
    """


class Palette(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.okolitsa.Commands",flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.window=None
        self.history=[]
        self.picks=[]
        self.cursor=0
        self.closing=False

    def do_command_line(self, line):
        args=line.get_arguments()[1:]
        if self.window:
            if not args or args==["close"]:
                self.close()
                return 0
            if args[0] in self.pages:
                self.navigate(args[0], " ".join(args[1:]))
                return 0
            return 2
        if args==["close"]: return 0
        if args and args[0] not in LABELS: return 2
        locale_ui.reload_language()
        self.pages=build_lists()
        if args and args[0] not in self.pages: return 2
        self.colors=read_colors()
        self.catalog=read_json(CATALOG)
        self.accent=mix(self.colors["primary"], self.colors["on_surface"], .63)
        self.win_init()
        start=args[0] if args else "home"
        if start!="home":self.history=[("home","",0)]
        self.navigate(start, " ".join(args[1:]))
        self.window.present()
        self.input.grab_focus()
        self.input.set_position(-1)
        return 0

    def glyph(self, name, size=19):
        return icon(name if name in PATHS else "apps",self.accent,size)

    def win_init(self):
        self.window=win=Gtk.ApplicationWindow(application=self,title=tr("Околица"))
        win.add_css_class("ok-palette")
        win.set_decorated(False)
        Layer.init_for_window(win)
        Layer.set_namespace(win,"okolitsa-menu")
        Layer.set_layer(win,Layer.Layer.OVERLAY)
        for pos in (Layer.Edge.TOP,Layer.Edge.LEFT,Layer.Edge.BOTTOM,Layer.Edge.RIGHT):
            Layer.set_anchor(win,pos,True)
        Layer.set_exclusive_zone(win,-1)
        Layer.set_keyboard_mode(win,Layer.KeyboardMode.EXCLUSIVE)
        screen=Gdk.Display.get_default()
        geom=screen.get_monitors().get_item(0).get_geometry()
        self.maxrows=max(3,min(9,(geom.height-164)//42))
        css=Gtk.CssProvider()
        extra=[]
        self.chips={}
        for item in self.catalog.values():
            for color in item["palette"].values():
                if color not in self.chips and re.fullmatch("#[0-9a-fA-F]{6}",color):
                    key="c"+color[1:]
                    self.chips[color]=key
                    extra.append(f".ok-palette .chip.{key} {{background:{color};box-shadow:inset 0 0 0 1px rgba(120,120,130,.32);}}")
        css.load_from_string(theme_css(self.colors)+"\n".join(extra))
        Gtk.StyleContext.add_provider_for_display(screen,css,810)
        v=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        v.set_halign(Gtk.Align.CENTER)
        # Anchor the search line, so filtering does not move it under the pointer.
        v.set_valign(Gtk.Align.START)
        v.set_margin_top(max(12,(geom.height-(108+42*min(8,self.maxrows)))//2))
        v.set_size_request(min(538, max(260,geom.width-36)), -1)
        v.add_css_class("command-box")
        self.frame=v
        win.set_child(v)
        self.header=header=Gtk.Box(spacing=12)
        header.add_css_class("search")
        self.nav=Gtk.Button()
        self.nav.add_css_class("nav")
        self.nav.connect("clicked",lambda *_:self.back())
        self.nav.set_focusable(False)
        header.append(self.nav)
        self.input=entry=Gtk.Entry(hexpand=True)
        entry.set_has_frame(False)
        entry.set_width_chars(11)
        entry.update_property([Gtk.AccessibleProperty.LABEL],[tr("Поиск команд и приложений")])
        entry.connect("changed",self.changed)
        entry.connect("activate",lambda *_:self.pick())
        header.append(entry)
        self.clear_button = Gtk.Button(child=self.glyph("close", 16), focusable=False, visible=False)
        self.clear_button.add_css_class("nav")
        self.clear_button.connect("clicked", self.clear_query)
        header.append(self.clear_button)
        self.crumb=Gtk.Label()
        self.crumb.add_css_class("location")
        header.append(self.crumb)
        v.append(header)
        scroller=self.scroller=Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_height(True)
        scroller.set_max_content_height(12+42*self.maxrows)
        scroller.set_overlay_scrolling(True)
        self.rows=Gtk.ListBox()
        self.rows.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.rows.set_activate_on_single_click(True)
        self.rows.connect("row-activated",lambda box,r:self.pick(r.get_index()))
        scroller.set_child(self.rows)
        v.append(scroller)
        self.empty=Gtk.Label(label=tr("Ничего не найдено"))
        self.empty.add_css_class("empty")
        v.append(self.empty)
        foot=Gtk.Box(spacing=12)
        foot.add_css_class("foot")
        self.legend=Gtk.Label(xalign=0,hexpand=True)
        self.state=Gtk.Label(xalign=1)
        foot.append(self.legend)
        foot.append(self.state)
        v.append(foot)
        keys=Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed",self.key)
        win.add_controller(keys)
        click=Gtk.GestureClick()
        click.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        click.connect("pressed",self.outside)
        win.add_controller(click)

    def outside(self,gesture,count,x,y):
        w=self.window.pick(x,y,Gtk.PickFlags.DEFAULT)
        if w is None or (w is not self.frame and not w.is_ancestor(self.frame)):
            self.close()

    def navigate(self, section, text="", cursor=0):
        self.section=section
        self.crumb.set_text(tr(LABELS[section]))
        self.nav.set_child(self.glyph("mark" if section=="home" else "back",22))
        self.nav.set_tooltip_text(tr("Закрыть") if section=="home" else tr("Назад"))
        self.input.set_placeholder_text(tr("Найти команду или приложение…") if section=="home" else tr("Поиск…"))
        self.filling=True
        self.input.set_text(text)
        self.input.set_position(-1)
        self.filling=False
        if section=="themes" and not text and not cursor:
            cursor=next((i for i,r in enumerate(self.pages[section]) if r.hint=="✓"),0)
        if section == "language" and not text:
            cursor = locale_ui.CHOICES.index(locale_ui.choice())
        self.refresh(cursor)
        self.input.grab_focus()

    def clear_query(self, *_):
        self.input.set_text("")
        self.input.grab_focus()

    def changed(self,entry):
        if not self.filling:self.refresh(0)

    def row_icon(self,r):
        if r.kind=="launch" and r.value.get_icon():
            image=Gtk.Image.new_from_gicon(r.value.get_icon())
            image.set_pixel_size(20)
            return image
        return self.glyph(r.icon,20)

    def refresh(self,cursor):
        query=self.input.get_text()
        self.clear_button.set_visible(bool(query))
        self.clear_button.set_tooltip_text(tr("Очистить поиск · Esc"))
        self.picks=matches(self.pages,self.section,query)
        self.rows.remove_all()
        self.empty.set_visible(not self.picks)
        self.scroller.set_visible(bool(self.picks))
        self.scroller.get_vadjustment().set_value(0)
        for item in self.picks:
            row=Gtk.ListBoxRow(focusable=False)
            line=Gtk.Box(spacing=13)
            line.append(self.row_icon(item))
            label=Gtk.Label(label=item.title,hexpand=True,xalign=0,ellipsize=Pango.EllipsizeMode.END)
            label.set_max_width_chars(32)
            if item.kind=="launch":
                label.set_wrap(True)
                label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
                label.set_ellipsize(Pango.EllipsizeMode.NONE)
                row.set_tooltip_text(tr("Ctrl+D  •  Добавить в избранное или убрать"))
            line.append(label)
            if item.kind=="theme":
                swatches=Gtk.Box(spacing=5,valign=Gtk.Align.CENTER)
                for role in ("surface","primary","secondary","tertiary","on_surface"):
                    chip=Gtk.Box()
                    chip.add_css_class("chip")
                    co=self.catalog[item.value]["palette"][role]
                    if co in self.chips:chip.add_css_class(self.chips[co])
                    swatches.append(chip)
                line.append(swatches)
            hint=item.hint
            if query.strip() and item.section!="home" and self.section=="home":
                hint=tr(LABELS[item.section])
            if hint=="✓":
                line.append(self.glyph("check",17))
            elif hint:
                tip=Gtk.Label(label=hint,xalign=1,ellipsize=Pango.EllipsizeMode.END)
                tip.add_css_class("hint")
                tip.set_max_width_chars(17)
                line.append(tip)
            if item.kind=="takt":
                more = Gtk.Button(child=self.glyph("right", 16), focusable=False)
                more.add_css_class("flat")
                more.set_tooltip_text(tr("Инструменты Такта"))
                more.connect("clicked", lambda *_: self.open_tools())
                line.append(more)
            elif item.kind=="open":
                line.append(self.glyph("right",16))
            row.set_child(line)
            row.update_property([Gtk.AccessibleProperty.LABEL],[item.title])
            self.rows.append(row)
        if not self.picks: self.legend.set_text(tr("Попробуйте другой запрос"))
        self.move_to(cursor)
        self.state.set_text(tr("Esc Очистить") if query else (tr("Esc Назад") if self.history else tr("Esc Закрыть")))

    def move_to(self,index):
        if not self.picks:return
        self.cursor=index % len(self.picks)
        row=self.rows.get_row_at_index(self.cursor)
        self.rows.select_row(row)
        if self.picks[self.cursor].kind=="takt":
            self.legend.set_text(tr("Открыть · Enter     Инструменты · →"))
        elif self.picks[self.cursor].kind=="launch":
            self.legend.set_text(tr("↵ Открыть   Ctrl D Избранное"))
        else:
            self.legend.set_text(tr("↑↓ Выбор   ↵ ") + (tr("Применить") if self.picks[self.cursor].kind in ("language","theme") else tr("Открыть")))
        def follow():
            if self.closing:return False
            adj=self.scroller.get_vadjustment()
            if not row.get_parent():return False
            valid,bounds=row.compute_bounds(self.rows)
            if not valid:return False
            top=bounds.get_y()
            if top<adj.get_value():
                adj.set_value(top)
            elif top+54>adj.get_value()+adj.get_page_size():
                adj.set_value(top+54-adj.get_page_size())
            return False
        GLib.timeout_add(30,follow)

    def key(self,event,k,code,state):
        ctrl=bool(state & Gdk.ModifierType.CONTROL_MASK)
        if ctrl and (code == 41 or k == Gdk.KEY_f):
            self.input.grab_focus()
            self.input.select_region(0, -1)
        elif ctrl and code==40 and self.picks and self.picks[self.cursor].kind=="launch":
            app=self.picks[self.cursor].value
            try:
                applications.set_pin(app,applications.key(app) not in applications.pinned())
                self.pages=build_lists()
                items=matches(self.pages,self.section,self.input.get_text())
                self.refresh(next((i for i,r in enumerate(items) if r.kind=="launch" and r.value.get_id()==app.get_id()),0))
            except (ValueError,subprocess.SubprocessError) as e:self.legend.set_text(str(e))
        elif ctrl and (code == 30 or k==Gdk.KEY_u):
            self.clear_query()
        elif k==Gdk.KEY_Escape:
            if self.input.get_text():self.input.set_text("")
            else:self.back()
        elif k==Gdk.KEY_BackSpace and not self.input.get_text() and self.history:
            self.back()
        elif k==Gdk.KEY_Left and not self.input.get_text() and self.history:
            self.back()
        elif k == Gdk.KEY_Right and self.picks and can_enter(self.input, state):
            item = self.picks[self.cursor]
            if item.kind == "takt":
                self.open_tools()
            elif item.kind == "open":
                self.pick()
            else:
                return False
        elif k in (Gdk.KEY_Down,Gdk.KEY_Tab) or (ctrl and k in (Gdk.KEY_n,Gdk.KEY_j)):
            self.move_to(self.cursor+1)
        elif k in (Gdk.KEY_Up,Gdk.KEY_ISO_Left_Tab) or (ctrl and k in (Gdk.KEY_p,Gdk.KEY_k)):
            self.move_to(self.cursor-1)
        elif k in (Gdk.KEY_Page_Down,Gdk.KEY_Page_Up):
            self.move_to(max(0,min(len(self.picks)-1,self.cursor+(1 if k==Gdk.KEY_Page_Down else -1)*self.maxrows)))
        elif k in (Gdk.KEY_Home,Gdk.KEY_End) and not self.input.get_text():
            self.move_to(0 if k==Gdk.KEY_Home else -1)
        else:return False
        return True

    def open_tools(self):
        self.history.append((self.section, self.input.get_text(), self.cursor))
        self.navigate("takt")

    def pick(self,index=None):
        if self.closing or not self.picks:return
        idx=self.cursor if index is None else index
        if not 0 <= idx < len(self.picks):return
        item=self.picks[idx]
        if item.kind=="language":
            try:
                locale_ui.save(item.value)
            except OSError as error:
                self.legend.set_text(tr("Не удалось сохранить язык"))
                print(error, file=sys.stderr)
                return
            self.pages = build_lists()
            self.window.set_title(tr("Околица"))
            self.input.update_property([Gtk.AccessibleProperty.LABEL],[tr("Поиск команд и приложений")])
            self.empty.set_text(tr("Ничего не найдено"))
            self.navigate("language", cursor=locale_ui.CHOICES.index(item.value))
            return
        if item.kind=="open":
            self.history.append((self.section,self.input.get_text(),idx))
            self.navigate(item.value)
            return
        self.close(item)

    def back(self):
        if self.history:self.navigate(*self.history.pop())
        else:self.close()

    def close(self,item=None):
        if self.closing:return
        self.closing=True
        self.hold()
        self.window.set_visible(False)
        def finish():
            try:
                if item:dispatch(item)
            except (GLib.Error,OSError,subprocess.SubprocessError,ValueError) as e:
                print(e,file=sys.stderr)
                subprocess.run(["notify-send","-a",tr("Околица"),tr("Команда недоступна"),item.title],check=False)
            finally:
                self.release()
                self.quit()
            return False
        GLib.timeout_add(125 if item and item.kind=="niri" else 45,finish)


if __name__=="__main__":
    if sys.argv[1:]==["--check"]:
        menus=build_lists()
        for name,items in menus.items():
            print(name,len(items))
        for query in ("настр","settings","kitty","диски","звук","tokyo","обои","расширения","ыуеештпы"):
            print(query,[item.title for item in matches(menus,"home",query)[:2]])
        sys.exit(0)
    sys.exit(Palette().run(sys.argv))
