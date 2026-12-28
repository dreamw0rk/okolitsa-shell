# Сборка и проверка

## Профиль оформления

В чистом клоне из корня репозитория выполните `bash packaging/build.sh x86_64` или `bash packaging/build.sh aarch64`. Нужны Bash, Git, Python 3 и Docker с поддержкой выбранной архитектуры. Скрипт собирает файлы из HEAD в отдельном контейнере ALT, а затем создаёт архив и `SHA256SUMS` в `dist/`. Для локальных копий upstream можно задать `NITI_SOURCE` и `SETTINGS_SOURCE`.

В распакованном релизе `python3 verify.py` проверяет установку, обновление, переключатели и откат во временной копии профиля. Для теста нужны уже созданные стили Niti и установленная галерея. После установки плагина `python3 check-menu.py` проверяет меню, виджет, значки и клавиши.

## Виджет каталога

[Сборка виджета, упаковка и проверка подписи](../packaging/niti/README.md#подготовка-выпуска) описаны отдельно. Для проверки официальных архивов нужен только открытый ключ. Публикация от своего имени требует собственной пары ключей и идентификатора издателя.

## Исходники компонентов

- [NitiVala](../LICENSES/Niti-LICENSE) поставляется в релизе как `NitiVala-source.tar.gz`. Изменения в сетке и сервисе приложений находятся в [appgrid.patch](../appgrid.patch).
- [NiriSettings](../LICENSES/NiriSettings-LICENSE) поставляется как `NiriSettings-base.tar.gz`. Сначала применяется [патч галереи](../themes/niri-settings.patch), затем для полного варианта [патч оформления](../local-style.patch).
- Для метаданных GTK предусмотрена [лицензия gtk4-layer-shell](../LICENSES/Gtk4LayerShell-LICENSE). [Темы Omarchy](https://github.com/basecamp/omarchy/tree/f4378f0de5b44d331ee943746a97872b718a6c18/themes) скачиваются отдельно с проверкой контрольных сумм по [манифесту](../themes/manifest.json).
