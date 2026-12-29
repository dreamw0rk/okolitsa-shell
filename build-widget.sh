#!/usr/bin/env bash
# Run in the ALT build container with the pinned Niti.Widget interface in /api.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
dest=$PWD
src=packaging/niti/widget.vala
[[ -f "$src" ]] || src=widget.vala
cp "$src" "$work/"
cd "$work"
cp /api/niti-widget.vala .
deps=(--pkg gtk4 --pkg libpeas-2)
valac -C --library=niti-widget-1.0 --header=niti-widget.h "${deps[@]}" niti-widget.vala
gcc -w -fPIC -O2 -shared -I. niti-widget.c -Wl,-soname,libniti-widget-1.0.so.0 -o libniti-widget-1.0.so $(pkg-config --libs --cflags gtk4 libpeas-2)
valac -C --vapidir=. --pkg niti-widget-1.0 "${deps[@]}" widget.vala
gcc -w -fPIC -O2 -shared -I. widget.c -L. -lniti-widget-1.0 -Wl,-z,defs -o "$dest/libokolitsa-shell.so" $(pkg-config --libs --cflags gtk4 libpeas-2)
nm -D "$dest/libokolitsa-shell.so" | grep -E 'peas_register_types|niti_widget_get_type'
