# Околица

[Проверить совместимость и установить](https://dreamw0rk.github.io/takt/#okolitsa) · [Оставить отзыв](https://github.com/dreamw0rk/okolitsa-shell/issues/new)

Пользовательский плагин для **ALT Atomic Niri**. Объединяет 14 компонентов оформления Niti, от панели и шторки до меню питания, уведомлений и блокировки. Добавляет командное меню, избранное, светлые и тёмные значки и галерею из 19 тем Omarchy с 76 обоями. Сохраняет исходное оформление пользователя.

**Super + Alt + Space** открывает команды, **Super + G** показывает приложения, **Ctrl + D** закрепляет выбранное приложение. Отдельный [Такт](https://github.com/dreamw0rk/takt) появляется в командном меню после установки и открывается по **Super + P**.

Начиная с версии 6.0.1 в обе темы значков включён метроном. Чтобы он менялся вместе с остальными значками, обновите «Такт» до 0.6.2 или новее и включите «Значки Околицы».

![Меню приложений с избранным](docs/grid.png)

## Через каталог Niti · 6.1.0

Откройте **Настройки → Расширения → Добавить плагин по ссылке** и вставьте адрес источника

```text
https://altlinux.space/mindw0rk/okolitsa-shell
```

Нажмите «Добавить», затем «Установить» у «Околицы». Проверьте издателя `mindw0rk` и отпечаток [открытого ключа](packaging/niti/okolitsa-shell.pub).

```text
SHA256:8c1e9da940fd0b74832d51766ee22bce2c3d379128b771a1d310625c1a541150
```

На панели появится кнопка с тремя ползунками. Командное меню доступно сразу. Оформление подключается в окне виджета отдельным действием. Для полного удаления сначала уберите оформление в этом окне, затем отключите и удалите сам виджет в Niti. [Подробная инструкция](packaging/niti/README.md) · [Подписанный релиз](https://altlinux.space/mindw0rk/okolitsa-shell/releases/tag/v6.1.0)

## Совместимость

Целевая система — ALT Atomic Niri с NitiVala [7d88b11](https://altlinux.space/plafonlinux/NitiVala/commit/7d88b11838948a76037fc4aabbcf9ad3a26b1150), NiriSettings [b391763](https://altlinux.space/atomicniri/NiriSettings/commit/b3917638022d691cd888fff4967146367286573f) и пакетами ALT Sisyphus от 26.12.2026. Нужны NitiPluginReg, libniti-widget-1.0.so.0, libpeas 2, GTK 4, gtk4-layer-shell 1.3.0, Dart Sass, Python 3, PyGObject и systemd пользователя. Для кириллицы и подписей клавиш подойдут системные шрифты ALT, например fonts-ttf-adwaita и fonts-ttf-fira-code.

Панель Niti должна хотя бы раз запуститься и создать стили. Плагин добавляет библиотеки только для служб текущего пользователя. Перед переходом на несовместимую версию Niti отключите «Меню приложений» или пересоберите библиотеки под новую версию.

## Ручная установка · 6.0.1

[Intel и AMD · x86_64](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.0.1/okolitsa-shell-6.0.1-linux-x86_64.tar.gz) · [ARM64 · aarch64](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.0.1/okolitsa-shell-6.0.1-linux-aarch64.tar.gz) · [SHA256SUMS](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.0.1/SHA256SUMS)

Выберите архив по выводу `uname -m`. Скачайте его и файл `SHA256SUMS` в одну папку. В сеансе Niri выполните без `sudo`

```sh
archive="okolitsa-shell-6.0.1-linux-$(uname -m).tar.gz"
grep -F "  $archive" SHA256SUMS | sha256sum -c - &&
  tar -xzf "$archive" &&
  cd "${archive%.tar.gz}" &&
  sha256sum -c SHA256SUMS --quiet
```

В распакованном каталоге выберите один из вариантов.

**Со штатным окном настроек** выполните `python3 manage.py install --styles-only`. В этом режиме компоненты управляются из терминала.

**С галереей и переключателями** сначала [установите галерею](themes/README.md#установка-галереи) в каталоге `themes/`, если её ещё нет. Затем из корня распакованного релиза выполните `python3 manage.py install`. Перезапустите «Настройки» через Ctrl + Q и откройте **Расширения → Локальное оформление → Околица**. Для выбора палитры перейдите в **Внешний вид → Стиль → Из темы**.

**Для обновления** выполните `python3 manage.py upgrade`. Повторно устанавливать галерею не нужно. При установке кнопки меню панель Niti перезапускается. Для удаления плагина выполните `python3 manage.py uninstall`. Галерея и сохранённые палитры останутся в профиле.

## Управление

```sh
~/.local/bin/okolitsa-shell status
~/.local/bin/okolitsa-shell set panel shade apps
~/.local/bin/okolitsa-shell on
~/.local/bin/okolitsa-shell off
```

Команда `set` задаёт полный набор активных компонентов. Оформление экрана входа Seni устанавливается отдельно и затрагивает профиль приветствия. Подробности в [руководстве](docs/guide.md).

<img src="docs/menu.png" width="540" alt="Командное меню Околицы">

## Сборка и проверка

В чистом клоне выполните `bash packaging/build.sh x86_64` или `bash packaging/build.sh aarch64`. Нужны Bash, Git, Python 3 и Docker с поддержкой выбранной архитектуры. Скрипт собирает файлы из HEAD в отдельном контейнере ALT, а затем создаёт архив и `SHA256SUMS` в `dist/`. Для локальных копий upstream можно задать `NITI_SOURCE` и `SETTINGS_SOURCE`.

В распакованном релизе `python3 verify.py` проверяет установку, обновление, переключатели и откат во временной копии профиля. Для теста нужны уже созданные стили Niti и установленная галерея. После установки плагина `python3 check-menu.py` проверяет меню, виджет, значки и клавиши.

## Исходники компонентов

- [NitiVala](Niti-LICENSE) поставляется в релизе как `NitiVala-source.tar.gz`. Изменения в сетке и сервисе приложений находятся в [appgrid.patch](appgrid.patch).
- [NiriSettings](NiriSettings-LICENSE) поставляется как `NiriSettings-base.tar.gz`. Сначала применяется [патч галереи](themes/niri-settings.patch), затем для полного варианта [патч оформления](local-style.patch).
- Для метаданных GTK предусмотрена [лицензия gtk4-layer-shell](Gtk4LayerShell-LICENSE). [Темы Omarchy](https://github.com/basecamp/omarchy/tree/f4378f0de5b44d331ee943746a97872b718a6c18/themes) скачиваются отдельно с проверкой контрольных сумм по [манифесту](themes/manifest.json).
