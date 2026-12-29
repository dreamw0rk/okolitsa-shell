"""User preference for the Okolitsa UI only. Never change the session locale."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

CHOICES = ("system", "ru", "en")
FILE = Path.home() / ".config/okolitsa-shell/language"


def resolve(choice, env):
    if choice in ("ru", "en"):
        return choice
    locale = env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG", "")
    if locale in ("C", "POSIX"):
        return "en"
    for tag in [*env.get("LANGUAGE", "").split(":"), locale]:
        base = tag.lower().split(".", 1)[0].split("@", 1)[0].replace("-", "_").split("_", 1)[0]
        if base in ("ru", "en"):
            return base
    return "en"


def choice():
    try:
        value = FILE.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return "system"
    return value if value in CHOICES else "system"


def save(value):
    if value not in CHOICES:
        raise ValueError(value)
    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with NamedTemporaryFile("w", encoding="ascii", dir=FILE.parent, delete=False) as tmp:
        try:
            tmp.write(value + "\n")
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(tmp.name, FILE)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    reload_language()


def reload_language():
    global language
    language = resolve(choice(), os.environ)


def tr(text):
    return EN.get(text, text) if language == "en" else text


def names():
    return [tr("Системный"), "Русский", "English"]


reload_language()

EN = {
    "Карман": "Pocket",
    "Осталось {} мин": "{} min left",
    "Фокус": "Focus",
    "Универсальный поиск": "Universal search",
    "Фильтр меню": "Menu filter",
    "Найти пункт меню…": "Filter menu…",
    "Фокус на {} мин": "Focus for {} min",
    "Завершить фокус": "End focus",
    "Фокус завершён": "Focus ended",
    "Фокус уже включён": "Focus is already on",
    "Не удалось включить фокус": "Could not start focus",
    "Очистить поиск · Esc": "Clear search · Esc",
    "Околица": "Okolitsa",
    "Приложения": "Applications",
    "Окна": "Windows",
    "Оформление": "Appearance",
    "Темы": "Themes",
    "Снимки экрана": "Screenshots",
    "Настройки": "Settings",
    "Инструменты": "Tools",
    "Система": "System",
    "Сеть": "Network",
    "Уведомления": "Notifications",
    "Внешний вид": "Appearance",
    "Обои": "Wallpapers",
    "Дисплеи": "Displays",
    "Ночной свет": "Night light",
    "Звук": "Sound",
    "Питание": "Power",
    "Меню питания": "Power menu",
    "Клавиатура": "Keyboard",
    "Приложения по умолчанию": "Default apps",
    "Сетевые учётные записи": "Online accounts",
    "Пользователи": "Users",
    "Макеты окон": "Window layouts",
    "Менеджер окон": "Window manager",
    "Рабочий стол": "Desktop",
    "Быстрое меню": "Quick menu",
    "Луч": "Luch",
    "Печать и сканы": "Printing and scanning",
    "Расширения": "Extensions",
    "Поиск": "Search",
    "Общий доступ": "Sharing",
    "Диагностика": "Diagnostics",
    "О системе": "About",
    "Горячие клавиши": "Keyboard shortcuts",
    "Сетка приложений": "App grid",
    "Глобальный поиск": "Global search",
    "Такт": "Takt",
    "Обзор рабочих столов": "Workspace overview",
    "Переключатель окон": "Window switcher",
    "Окно": "Window",
    "Следующие обои": "Next wallpaper",
    "Предыдущие обои": "Previous wallpaper",
    "Выбрать обои": "Choose wallpaper",
    "Внешний вид и шрифты": "Appearance and fonts",
    "Настроить Околицу": "Configure Okolitsa",
    "Выбрать область": "Select an area",
    "Весь экран": "Full screen",
    "Активное окно": "Active window",
    "Открыть терминал": "Open terminal",
    "Файлы": "Files",
    "Магазин приложений": "App store",
    "Сундук": "Sunduk",
    "Монитор ресурсов": "System monitor",
    "Обновления системы": "System updates",
    "Быстрые настройки": "Quick settings",
    "Календарь": "Calendar",
    "Заблокировать экран": "Lock screen",
    "Питание и выход": "Power and session",
    "Поиск команд и приложений": "Search commands and applications",
    "Ничего не найдено": "No results",
    "Закрыть": "Close",
    "Назад": "Back",
    "Найти команду или приложение…": "Find a command or application…",
    "Поиск…": "Search…",
    "Ctrl+D  •  Добавить в избранное или убрать": "Ctrl+D  •  Add to or remove from favorites",
    "Применить": "Apply",
    "Открыть": "Open",
    "Попробуйте другой запрос": "Try another search",
    "↑↓ Выбор   ↵ ": "↑↓ Select   ↵ ",
    "Esc Очистить": "Esc Clear",
    "Esc Назад": "Esc Back",
    "Esc Закрыть": "Esc Close",
    "↵ Открыть   Ctrl D Избранное": "↵ Open   Ctrl D Favorites",
    "Команда недоступна": "Command unavailable",
    "Диски GNOME": "GNOME Disks",
    "Диски Niti": "Niti Disks",
    "Терминал kitty": "kitty terminal",
    "Достигнут предел избранного": "Favorites limit reached",
    "Не удалось изменить избранное": "Could not update favorites",
    "Панель": "Panel",
    "Шторка": "Quick settings",
    "Меню приложений": "App menu",
    "Виджеты": "Widgets",
    "Экранные индикаторы": "On-screen indicators",
    "Диалоги": "Dialogs",
    "Настройки Niti": "Niti Settings",
    "Приложения GTK": "GTK apps",
    "Блокировка": "Lock screen",
    "Значки Околицы": "Okolitsa icons",
    "Командное меню": "Command menu",
    "Сначала установите оформление.": "Install the desktop profile first.",
    "NITI   /   ОКОЛИЦА   6.3.0": "NITI   /   OKOLITSA   6.3.0",
    "Оформление установлено": "Desktop profile installed",
    "Оформление рабочего стола": "Desktop appearance",
    "Выберите компоненты. Изменения вступят в силу после нажатия «Применить».": "Choose components, then select Apply to save your changes.",
    "Оформление добавит стили, значки и сочетание Super + Alt + Пробел. Сетка и поиск останутся штатными. ": "The profile adds styles, icons and Super + Alt + Space. Niti keeps its own grid and search. ",
    "Стиль штатного окна «Утро». Перезапустите «Настройки» после изменения.": "Styles the system Morning interface. Reopen Settings after changing this option.",
    "Прежние файлы настроек сохранены. Закройте «Настройки» через Ctrl+Q и откройте снова.": "Previous Settings files backed up. Quit Settings with Ctrl+Q and reopen it.",
    " Ярлыки прежних настроек Околицы будут сохранены в резервной копии. Закройте «Настройки» через Ctrl+Q и откройте снова.": " The old Okolitsa Settings launchers will be backed up. Quit Settings with Ctrl+Q and reopen it.",
    "Штатное окно настроек сохранится.": "Your current settings window will stay in place.",
    "Открыть командное меню": "Open command menu",
    "Обновить": "Update",
    "Удалить оформление": "Remove styling",
    "Установить оформление": "Install styling",
    "Перед удалением виджета из Niti удалите здесь оформление, если хотите вернуть исходный вид рабочего стола. Галерея Omarchy устанавливается отдельно.": "To restore your original desktop, remove the styling here before removing the widget from Niti. Install the Omarchy gallery separately.",
    "Установить оформление?": "Install the desktop profile?",
    "Применить выбор?": "Apply these changes?",
    "Обновить установленное оформление?": "Update the desktop profile?",
    "Удалить оформление?": "Remove styling?",
    "Установить": "Install",
    "Удалить": "Remove",
    "Будут подключены 14 компонентов. Библиотеки Niti останутся штатными.": "This enables 14 components and keeps the system Niti libraries.",
    "Только оформление поиска и сетки.": "Only changes how search and the grid look.",
    "Обновите профиль, чтобы управлять сеткой отдельно.": "Update the profile to manage the grid separately.",
    "Штатная сетка Niti": "System Niti grid",
    "Прежняя сетка Околицы": "Legacy Okolitsa grid",
    "Совместимость с предыдущей версией": "Compatibility with older versions",
    "Настройки служб расходятся": "Service settings differ",
    "Вернуть прежнюю": "Restore legacy grid",
    "Перейти на штатную": "Use system grid",
    "Перейти на штатную сетку Niti?": "Use the system Niti grid?",
    "Вернуть прежнюю сетку?": "Restore the legacy grid?",
    "Избранное и папки сохранятся. Отдельная полоса избранного и Ctrl+D в сетке могут исчезнуть. Прежние библиотеки останутся в профиле для возврата.": "Favorites and folders are kept. The favorites strip and Ctrl+D may disappear from the grid. The old libraries stay in your profile for rollback.",
    "Панель и сетка снова загрузят сохранённые библиотеки Околицы. Они могут быть несовместимы с обновлённой Niti.": "The panel and grid will load the saved Okolitsa libraries. They may be incompatible with an updated Niti.",
    "Нет проверенной копии прежних библиотек сетки.": "No verified copy of the legacy grid libraries is available.",
    "Компоненты, для которых снят выбор, будут отключены.": "Unchecked components will be turned off.",
    "Левый клик и Super + Alt + Пробел открывают меню. Правый клик или Shift+F10 — настройки.": "Left-click or press Super + Alt + Space for the menu. Right-click or use Shift+F10 for settings.",
    "Выбор компонентов сохранится. Вместо двух кнопок останется один виджет Околицы.": "Your component choices are kept. A single Okolitsa widget replaces the two buttons.",
    "Стили и сочетание клавиш будут удалены. Виджет останется в Niti и откроет управление по клику.": "Removes the styling and shortcut. The widget stays in Niti and opens settings on click.",
    " Панель и сетка приложений могут перезапуститься.": " The panel and app grid may restart.",
    "Отмена": "Cancel",
    "Применяю изменения…": "Applying changes…",
    "Готово. Изменения применены.": "Changes applied.",
    "Не удалось применить изменения.": "Could not apply changes.",
    "Запускайте без sudo в сеансе Niri.": "Run in your Niri session without sudo.",
    "Запускайте без sudo в сеансе Niri": "Run in your Niri session without sudo",
    "Нет записи об установке": "No installation record found",
    "Проверьте резервную копию настроек": "Check the settings backup",
    "Оформление отключено. Резервная копия сохранена.": "Styling disabled. The backup has been kept.",
    "Отсутствует установленная версия": "No installed version found",
    "Проверьте исходную резервную копию настроек": "Check your original settings backup",
    "Уже установлено. Для включения выполните ~/.local/bin/okolitsa-shell on": "Already installed. Run ~/.local/bin/okolitsa-shell on to enable it.",
    "Распакуйте полный комплект Околицы.": "Extract the complete Okolitsa package.",
    "Проверьте символические ссылки в целевых путях": "Check symbolic links in the destination paths",
    "Требуется пользовательская сборка настроек «Околицы» или --styles-only": "Use the Okolitsa settings build or --styles-only",
    "Околица обновлена": "Okolitsa updated",
    "Околица включена": "Okolitsa enabled",
    "Не удалось переключить значки GTK": "Could not switch the GTK icon theme",
    "Уже существует другое расширение с тем же именем": "Another extension with this name is already installed",
    "Не пройдена проверка локального виджета Niti": "Local Niti widget verification failed",
    "Niti отключила виджет. Проверьте журнал панели.": "Niti disabled the widget. Check the panel log.",
    "Повторяющийся блок меню": "Duplicate menu block",
    "Команда меню была изменена вручную": "The menu command has been edited manually",
    "Super + Alt + Space уже используется": "Super + Alt + Space is already in use",
    "В binds.kdl нет блока binds": "No binds block in binds.kdl",
    "Сначала запустите сеанс Niri и настройте панель Niti": "Start Niri and configure the panel first",
    "Параметры панели изменены параллельно": "Panel settings changed during this operation",
    "Сохранена параллельная правка в {path}": "Preserved a concurrent edit in {path}",
    "Изменены маркеры модуля в main.scss": "Module markers in main.scss have changed",
    "Внутри блока модуля есть дополнительные правила": "The module block contains additional rules",
    "Сначала запустите панель Niti": "Start the Niti panel first",
    "Некорректный appgrid.json": "Invalid appgrid.json",
    "Настройки изменились во время проверки. Повторите попытку.": "Settings changed during verification. Try again.",
    "Оформление рабочего стола Niti": "Niti desktop appearance",
    "Запускайте в пользовательском сеансе": "Run in a user session",
    "Пример: okolitsa-shell set panel shade apps": "Example: okolitsa-shell set panel shade apps",
    "Язык интерфейса": "Interface language",
    "Системный": "System default",
    "Поиск в лаунчере": "Launcher search",
    "Черновик": "Scratchpad",
    "Беседа": "Chat",
    "Переводчик": "Translator",
    "Символы": "Symbols",
    "Буфер": "Clipboard",
    "Расписание": "Schedule",
    "Настройки лаунчера": "Launcher settings",
    "Инструменты Такта": "Takt tools",
    "Сменить язык": "Change language",
    "Выбор языка": "Language",
    "Меню Такта": "Takt menu",
    "Открыть · Enter     Инструменты · →": "Open · Enter     Tools · →",
    "Не удалось сохранить язык": "Could not save language",
    "Отказ от замены ссылки {path}": "Refusing to replace symbolic link {path}",
    "Файл {name} не подходит для {machine}. Проверьте архитектуру архива.": "File {name} is incompatible with {machine}. Check the archive architecture.",
    "Сохранены ручные изменения в {path}. Проверьте файл перед продолжением.": "Local changes found in {path}. Check the file before continuing.",
    "Сохранена предыдущая версия. Проверьте {PREVIOUS}": "Previous version saved. Check {PREVIOUS}",
    "Уже существует {path}": "Already exists: {path}",
    "Существующий файл {file}": "File exists: {file}",
    "Символическая ссылка вместо настроек {path}": "Symbolic link in place of settings: {path}",
    "Сохранена пользовательская тема {name}": "User theme preserved: {name}",
    "Сначала обновите виджет Околицы в Niti.": "Update the Okolitsa widget in Niti first.",
    "Сохранена прежняя команда {EXE}": "Previous command preserved: {EXE}",
    "Другие настройки загрузки в {f}": "Different startup settings in {f}",
    "Символическая ссылка вместо файла {path}": "Symbolic link in place of file {path}",
    "Не меняю ссылку {item}": "Refusing to change symbolic link {item}",
    "Уже существует собственный стиль {SCSS}": "Custom style already exists: {SCSS}"
}

# Retain both sets of search terms when the visible labels change.
ALIASES = {}
for ru, en in EN.items():
    ALIASES.setdefault(ru, []).append(en)
    ALIASES.setdefault(en, []).append(ru)
