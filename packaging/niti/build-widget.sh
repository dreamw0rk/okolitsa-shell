#!/usr/bin/env bash
# Run in ALT with the current Niti.Widget API, GTK 4, libpeas 2 and Vala.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
valac -C --directory="$work" --pkg gtk4 --pkg json-glib-1.0 --pkg libpeas-2 --pkg niti-widget-1.0 widget.vala
gcc -fPIC -O2 -shared "$work/widget.c" -Wl,-z,defs -o libokolitsa-shell.so \
    $(pkg-config --cflags --libs gtk4 json-glib-1.0 libpeas-2 niti-widget-1.0)
strip --strip-unneeded libokolitsa-shell.so
nm -D libokolitsa-shell.so | grep -E 'peas_register_types|niti_widget_get_type'
