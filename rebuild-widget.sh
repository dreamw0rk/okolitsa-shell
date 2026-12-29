#!/usr/bin/env bash
# Build the libpeas panel module in a disposable ALT Sisyphus container.
set -euo pipefail
cd "$(dirname "$0")"
case ${ARCH:-$(uname -m)} in
    x86_64|amd64) platform=amd64 ;;
    arm64|aarch64) platform=arm64 ;;
    *) echo "Set ARCH to x86_64 or aarch64" >&2; exit 2 ;;
esac
base=registry.altlinux.org/sisyphus/base@sha256:4851fdb6596a6c4a83e7fe0017556ebb589f1877119a53e8613872ef6de4aa99
c=$(docker run -d --platform "linux/$platform" "$base" sleep infinity)
trap 'docker rm -f "$c" >/dev/null' EXIT
docker exec "$c" mkdir /api /widget
if [[ -f niti-widget.vala ]]; then
    docker cp niti-widget.vala "$c":/api/
else
    curl -fsSL --retry 2 https://altlinux.space/plafonlinux/NitiVala/raw/commit/7d88b11838948a76037fc4aabbcf9ad3a26b1150/api/niti-widget.vala |
        docker exec -i "$c" bash -ec 'cat >/api/niti-widget.vala'
fi
src=packaging/niti/widget.vala
[[ -f "$src" ]] || src=widget.vala
docker cp "$src" "$c":/widget/
docker cp build-widget.sh "$c":/widget/
docker exec -i "$c" bash -se <<'BUILD'
echo "88933c135e226eb550d7a740beb98b3722d53ac75798d4aa8d0da519db832844  /api/niti-widget.vala" |sha256sum -c -
sed -i '/^rpm /s|http://ftp.altlinux.org/pub/distributions/ALTLinux Sisyphus/|https://rsync.altlinux.org/pub/distributions/archive/sisyphus/date/2026/12/26 |' /etc/apt/sources.list.d/alt.list
apt-get update
apt-get install -y pkg-config vala gcc libgtk4-devel libpeas2-devel libgtk4-layer-shell-gir
bash /widget/build-widget.sh
BUILD
docker cp "$c":/widget/libokolitsa-shell.so .
docker cp "$c":/usr/lib64/girepository-1.0/Gtk4LayerShell-1.0.typelib .
