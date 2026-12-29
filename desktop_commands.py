#!/usr/bin/python3
"""Shared, versioned desktop commands. No shell strings or user queries cross the boundary."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
sys.path.insert(0, str(ROOT))
from okolitsa_i18n import EN, tr
import subprocess

CATALOG = HOME/".local/share/okolitsa-themes/catalog.json"
THEME = HOME/".local/bin/okolitsa-theme"
THEME_KEY = HOME/".config/yantar/config.json"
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


@dataclass
class Row:
    title: str
    icon: str
    kind: str
    value: object
    hint: str = ""
    keywords: str = ""
    section: str = ""
    colors: tuple = ()


def shared_rows():
    """Shortcuts in the local menu. Only theme actions cross the application boundary."""
    pages = {
        "style": [],
        "themes": [],
        "settings": [Row(tr(name), icon, "settings", key, keywords=key+" "+tags)
                     for key, name, icon, tags in SETTINGS],
        "shots": [
            Row(tr("Выбрать область"), "camera", "niri", "screenshot", "Print", "скриншот область screenshot region"),
            Row(tr("Весь экран"), "display", "niri", "screenshot-screen", "Ctrl Print", "скриншот весь экран screenshot screen"),
            Row(tr("Активное окно"), "windows", "niri", "screenshot-window", "Alt Print", "скриншот окно screenshot window"),
        ],
        "tools": [Row(tr("Обновления системы"), "update", "updates", None, keywords="обновления update updates")],
        "system": [
            Row(tr("Быстрые настройки"), "sliders", "popup", "QuickCenter", keywords="шторка quick settings"),
            Row(tr("Календарь"), "calendar", "popup", "Calendar", keywords="calendar date"),
            Row(tr("О системе"), "info", "settings", "about"),
            Row(tr("Диагностика"), "monitor", "settings", "diag"),
        ],
    }
    selected = read_json(THEME_KEY)
    selected = selected.get("theme") if isinstance(selected, dict) else None
    catalog = read_json(CATALOG)
    if not isinstance(catalog, dict) or not os.access(THEME, os.X_OK):
        catalog = {}
    for key, data in catalog.items():
        if not re.fullmatch(r"(?:omarchy-[a-z0-9_-]{1,80}|00-okolitsa)", key):
            continue
        if not isinstance(data, dict) or not isinstance(data.get("name"), str):
            continue
        name = data["name"].strip()
        if not name or len(name)>96 or not isinstance(data.get("palette"), dict):
            continue
        palette = data["palette"]
        colors = tuple(palette.get(role) for role in ("surface", "primary", "secondary", "tertiary"))
        colors = tuple(c for c in colors if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c))
        pages["themes"].append(Row(name, "palette", "theme", key,
                                   "✓" if key == selected else "", "theme тема "+key, colors=colors))
        if key == selected and key.startswith("omarchy-") and isinstance(data.get("wallpapers"), list) and len(data["wallpapers"]) > 1:
            pages["style"].extend([
                Row(tr("Следующие обои"), "right", "wall", "next", keywords="сменить фон next wallpaper background"),
                Row(tr("Предыдущие обои"), "left", "wall", "prev", keywords="предыдущий фон previous wallpaper background"),
            ])
    pages["style"].extend([
        Row(tr("Выбрать обои"), "image", "settings", "wallpapers", keywords="фон wallpaper background обои"),
        Row(tr("Внешний вид и шрифты"), "settings", "settings", "appearance", keywords="fonts стиль"),
    ])
    return pages


def catalogue():
    # Keep v1 available for earlier clients without exporting the local menus.
    return {row.kind + "/" + row.value: row
            for items in shared_rows().values() for row in items
            if row.kind in ("theme", "wall")}


def describe(key, row):
    name = row.title
    en = EN.get(name, name) if row.kind != "theme" else name
    if row.kind == "theme" and row.value == "00-okolitsa":
        en = "Okolitsa"
    data = dict(id=key, ru=name, en=en, keywords=row.keywords, icon=row.icon, active=row.hint=="✓")
    if row.kind == "theme":
        data["colors"] = row.colors
    return data


def resolve(key):
    return catalogue().get(key)


def main(args):
    if args == ["list"]:
        import okolitsa_i18n
        okolitsa_i18n.language = "ru"
        print(json.dumps(dict(version=1, commands=[describe(k, r) for k, r in catalogue().items()]),
                         ensure_ascii=False))
        return 0
    if len(args) == 2 and args[0] == "run":
        row = resolve(args[1])
        if row:
            args = ["set", row.value] if row.kind == "theme" else [row.value]
            try:
                subprocess.run([THEME, *args], check=True, timeout=12)
                return 0
            except (OSError, subprocess.SubprocessError):
                return 1
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
