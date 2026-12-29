# Ручная установка · 6.2.0

**Ветка разработки.** Ручной архив содержит единый виджет. [Переход с двух кнопок](guide.md#переход-с-двух-кнопок). Используйте `python3 manage.py install`, для существующего профиля — `python3 manage.py upgrade`. Флаг `--styles-only` сохранён для прежних сценариев. Все варианты работают со штатными `niri-settings` и `nitisetctl`. [Открытие параметров и миграция](guide.md#штатные-настройки). Остальная часть страницы относится к архивам 6.2.0.

Здесь описан вариант без виджета управления. Для установки через каталог Niti используйте [инструкцию для 6.2.0](../packaging/niti/README.md). Если оформление уже установлено, выберите обновление. Повторная установка и новый снимок настроек не нужны.

## Совместимость

Целевая система — ALT Atomic Niri с NitiVala [7d88b11](https://altlinux.space/plafonlinux/NitiVala/commit/7d88b11838948a76037fc4aabbcf9ad3a26b1150), NiriSettings [b391763](https://altlinux.space/atomicniri/NiriSettings/commit/b3917638022d691cd888fff4967146367286573f) и пакетами ALT Sisyphus от 26.12.2026. Нужны NitiPluginReg, libniti-widget-1.0.so.0, libpeas 2, GTK 4, gtk4-layer-shell 1.3.0, Dart Sass, Python 3, PyGObject и systemd пользователя. Для кириллицы и подписей клавиш подойдут системные шрифты ALT, например fonts-ttf-adwaita и fonts-ttf-fira-code.

Панель Niti должна хотя бы раз запуститься и создать стили. В опубликованном выпуске 6.2.0 «Меню приложений» подключает локальные библиотеки для служб пользователя. В новых сборках включение стиля оставляет штатные библиотеки на месте. [Переход с 6.2.0](guide.md#штатная-сетка-и-обновление-с-620).

## Установка из архива

[Intel и AMD · x86_64](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.2.0/okolitsa-shell-6.2.0-linux-x86_64.tar.gz) · [ARM64 · aarch64](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.2.0/okolitsa-shell-6.2.0-linux-aarch64.tar.gz) · [SHA256SUMS](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.2.0/SHA256SUMS)

Выберите архив по выводу `uname -m`. Скачайте его и файл `SHA256SUMS` в одну папку. В сеансе Niri выполните без `sudo`

```sh
archive="okolitsa-shell-6.2.0-linux-$(uname -m).tar.gz"
grep -F "  $archive" SHA256SUMS | sha256sum -c - &&
  tar -xzf "$archive" &&
  cd "${archive%.tar.gz}" &&
  sha256sum -c SHA256SUMS --quiet
```

В распакованном каталоге выберите один из вариантов.

**Со штатным окном настроек** выполните `python3 manage.py install --styles-only`. В этом режиме компоненты управляются из терминала.

**С галереей и переключателями в 6.2.0** следуйте [инструкции из тега 6.2.0](https://github.com/dreamw0rk/okolitsa-shell/blob/v6.2.0/themes/README.md). Ветка разработки больше не устанавливает этот вариант окна.

**Для обновления** выполните `python3 manage.py upgrade`. Повторно устанавливать галерею не нужно. При установке кнопки меню панель Niti перезапускается. Для удаления плагина выполните `python3 manage.py uninstall`. Галерея и сохранённые палитры останутся в профиле.

## После установки

Откройте командное меню через **Super + Alt + Пробел**. Для проверки активных компонентов используйте `~/.local/bin/okolitsa-shell status`. Варианты настройки и возврата к исходному виду описаны в [руководстве](guide.md).
