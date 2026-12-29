# Ручная установка · 6.3.0

Ручной архив содержит единый виджет. Если расширение установлено из каталога, начните с [обновления в Niti](../packaging/niti/README.md). [Переход с двух кнопок](guide.md#переход-с-двух-кнопок).

При обновлении сохраните параметры и закройте «Настройки» через Ctrl+Q. [Как сохраняются прежние настройки](guide.md#штатные-настройки).

## Совместимость

Для ALT Atomic Niri нужны NitiPluginReg, Niti.Widget API 1, libpeas 2, GTK 4, gtk4-layer-shell, Dart Sass, Python 3, PyGObject и systemd пользователя. Переходы в настройки используют штатные `niri-settings` и `nitisetctl`. Проверены ARM64 и x86_64.

Панель Niti должна хотя бы раз запуститься и создать стили. Новая установка сохраняет штатные библиотеки. [Переход с 6.2.0](guide.md#штатная-сетка-и-обновление-с-620).

## Установка из архива

[Intel и AMD · x86_64](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.3.0/okolitsa-shell-6.3.0-linux-x86_64.tar.gz) · [ARM64 · aarch64](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.3.0/okolitsa-shell-6.3.0-linux-aarch64.tar.gz) · [SHA256SUMS](https://github.com/dreamw0rk/okolitsa-shell/releases/download/v6.3.0/SHA256SUMS)

Выберите архив по выводу `uname -m`. Скачайте его и файл `SHA256SUMS` в одну папку. В сеансе Niri выполните без `sudo`

```sh
archive="okolitsa-shell-6.3.0-linux-$(uname -m).tar.gz"
grep -F "  $archive" SHA256SUMS | sha256sum -c - &&
  tar -xzf "$archive" &&
  cd "${archive%.tar.gz}" &&
  sha256sum -c SHA256SUMS --quiet
```

В распакованном каталоге выполните одну из команд.

**Для первой установки** выполните `python3 manage.py install`. Флаг `--styles-only` принимается для совместимости.

Для дополнительных палитр и обоев [установите набор тем](../themes/README.md#установка-галереи) отдельно.

**Для обновления** выполните `python3 manage.py upgrade`. Повторно устанавливать галерею не нужно. При установке кнопки меню панель Niti перезапускается. Для удаления плагина выполните `python3 manage.py uninstall`. Галерея и сохранённые палитры останутся в профиле.

## После установки

Откройте командное меню через **Super + Alt + Пробел**. Для проверки активных компонентов используйте `~/.local/bin/okolitsa-shell status`. Варианты настройки и возврата к исходному виду описаны в [руководстве](guide.md).
