#!/usr/bin/env bash
# Run at the top of a patched NiriSettings tree after ninja -C out src/niri-settings.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export HOME=$(mktemp -d)
export XDG_CONFIG_HOME="$HOME/.config" GDK_BACKEND=broadway BROADWAY_DISPLAY=:8 GTK_A11Y=none
trap 'if [[ -n ${pid:-} ]];then kill "$pid"; fi; rm -rf -- "$HOME"' EXIT
mkdir -p "$HOME/.local/bin" "$XDG_CONFIG_HOME/niti-vala/styles"
cat > "$HOME/.local/bin/okolitsa-shell" <<'STUB'
#!/bin/bash
set -eu
printf '%s\n' "$*" >"$HOME/applied"
shift
{
    if (( $# )); then
        echo '// >>> okolitsa-shell'
        for part in "$@"; do echo "@include okolitsaShell.$part;"; done
        echo '// <<< okolitsa-shell'
    fi
} >"$XDG_CONFIG_HOME/niti-vala/styles/main.scss"
STUB
chmod +x "$HOME/.local/bin/okolitsa-shell"
"$HOME/.local/bin/okolitsa-shell" set panel shade apps calendar notifications power widgets overlays dialogs settings gtk lock icons commands
rm "$HOME/applied"
valac --pkg posix --pkg libadwaita-1 --pkg gee-0.8 --pkg json-glib-1.0 \
    -X -w -X -Iout/lib/src -X out/lib/src/libtuner-core.a -X -lm \
    out/lib/src/tuner-core.vapi src/pages/common/json-file.vala src/utils/dialog-util.vala \
    src/pages/extensions/extension-{model,page}.vala \
    --gresources=data/pages/extensions/extensions.gresource.xml --gresourcesdir=out/data/pages/extensions \
    out/data/pages/extensions/extensions-extensions.gresource-0.c "$here/check-switches.vala" -o "$HOME/check"
gtk4-broadwayd -a 127.0.0.1 :8 >"$HOME/display.log" 2>&1 &
pid=$!
sleep .25
dbus-run-session -- "$HOME/check"
