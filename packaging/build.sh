#!/usr/bin/env bash
# Run in a checkout. Build committed files only, with no host files mounted.
set -euo pipefail
cd "$(dirname "$0")/.."
case ${1:-$(uname -m)} in
    x86_64|amd64) arch=x86_64; platform=amd64 ;;
    aarch64|arm64) arch=aarch64; platform=arm64 ;;
    *) echo "Usage: bash packaging/build.sh x86_64|aarch64" >&2; exit 2 ;;
esac
git diff --quiet HEAD -- || { echo "Commit tracked changes first." >&2; exit 1; }
base=registry.altlinux.org/sisyphus/base@sha256:4851fdb6596a6c4a83e7fe0017556ebb589f1877119a53e8613872ef6de4aa99
work=$(mktemp -d)
c=
cleanup() {
    if [[ -n "$c" ]]; then docker rm -f "$c" >/dev/null || true; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
upstream() {
    local name=$1 url=$2 rev=$3 archive=$4
    git init -q "$work/$name"
    git -C "$work/$name" fetch -q --depth 1 "$url" "$rev"
    git -C "$work/$name" archive --format=tar.gz --prefix="$name/" "$rev" >"$work/$archive"
}
upstream NitiVala "${NITI_SOURCE:-https://altlinux.space/plafonlinux/NitiVala.git}" \
    7d88b11838948a76037fc4aabbcf9ad3a26b1150 NitiVala-source.tar.gz
upstream NiriSettings "${SETTINGS_SOURCE:-https://altlinux.space/atomicniri/NiriSettings.git}" \
    b3917638022d691cd888fff4967146367286573f NiriSettings-base.tar.gz
c=$(docker run -d --platform linux/"$platform" "$base" sleep infinity)
docker exec "$c" mkdir /project /artifacts
git archive HEAD | docker exec -i -w /project "$c" tar xf -
docker cp "$work/NitiVala-source.tar.gz" "$c":/project/
docker cp "$work/NiriSettings-base.tar.gz" "$c":/project/
docker exec -i -w /project "$c" bash -se <<'BUILD'
set -o pipefail
sed -i '/^rpm /s|http://ftp.altlinux.org/pub/distributions/ALTLinux Sisyphus/|https://rsync.altlinux.org/pub/distributions/archive/sisyphus/date/2026/12/26 |' /etc/apt/sources.list.d/alt.list
grep -q "^rpm .*2026/12/26 $(uname -m) classic" /etc/apt/sources.list.d/alt.list
apt-get update
mkdir /api /settings /gallery
tar xzf NitiVala-source.tar.gz --strip-components=2 -C /api NitiVala/api/niti-widget.vala
echo "88933c135e226eb550d7a740beb98b3722d53ac75798d4aa8d0da519db832844  /api/niti-widget.vala" | sha256sum -c -
tar xzf NiriSettings-base.tar.gz --strip-components=1 -C /settings
awk '/^BuildRequires:/ {print $2}' /settings/build-aux/altlinux/*.spec.in |
    grep -Ev '^(rust|rpm-|python3-module-pytest)' |
    xargs apt-get install -y pkg-config gtk4-update-icon-cache appstream libpeas2-devel \
        libgtk4-layer-shell-devel libgtk4-layer-shell-gir libsqlite3-devel git-core fontconfig-devel \
        rust rust-cargo gobject-introspection-devel libgtk4-gir-devel libadwaita-gir-devel \
        libjson-glib-gir-devel libpeas2-gir-devel libgtk4-layer-shell-devel-vala libgtk4-layer-shell-gir-devel
bash build-widget.sh
bash build-grid.sh
cp libokolitsa-menu.so libniti-*.so.0 /usr/lib64/girepository-1.0/Gtk4LayerShell-1.0.typelib /artifacts/
cd /settings
git apply /project/themes/niri-settings.patch
cp -a . /gallery/
git apply /project/local-style.patch
for dir in /settings /gallery; do
    cd "$dir"
    meson setup out --prefix=/usr --libdir=/usr/lib64 --libexecdir=/usr/lib --sysconfdir=/etc --buildtype=release
    ninja -j4 -C out src/niri-settings
done
strip -o /artifacts/niri-settings /settings/out/src/niri-settings
strip -o /artifacts/gallery-settings /gallery/out/src/niri-settings
BUILD
docker cp "$c":/artifacts/. "$work/"
python3 packaging/bundle.py "$arch" "$work"
