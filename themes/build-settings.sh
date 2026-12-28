#!/usr/bin/env bash
# Build just Niti Settings in a disposable ALT container on macOS or Linux.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
dest=${OUTPUT:-"$PWD/niri-settings"}
rev=b3917638022d691cd888fff4967146367286573f
case ${ARCH:-$(uname -m)} in
    x86_64|amd64) platform=amd64 ;;
    arm64|aarch64) platform=arm64 ;;
    *) echo "Set ARCH to x86_64 or aarch64" >&2; exit 2 ;;
esac
base=registry.altlinux.org/sisyphus/base@sha256:4851fdb6596a6c4a83e7fe0017556ebb589f1877119a53e8613872ef6de4aa99
work=$(mktemp -d)
c=
cleanup() {
    if [[ -n $c ]]; then docker rm -f "$c" >/dev/null; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
git init -q "$work/src"
git -C "$work/src" fetch -q --depth 1 "${SOURCE:-https://altlinux.space/atomicniri/NiriSettings.git}" "$rev"
git -C "$work/src" checkout -q --detach "$rev"
git -C "$work/src" apply "$here/niri-settings.patch"
if [[ -n ${EXTRA_PATCH:-} ]]; then
    git -C "$work/src" apply < "$EXTRA_PATCH"
fi
c=$(docker run -d --platform "linux/$platform" "$base" sleep infinity)
docker exec "$c" mkdir /src
COPYFILE_DISABLE=1 tar -C "$work/src" --exclude=.git -cf - . | docker exec -i -w /src "$c" tar -xf -
docker exec -i -w /src "$c" bash -se <<'BUILD'
set -o pipefail
sed -i '/^rpm /s|http://ftp.altlinux.org/pub/distributions/ALTLinux Sisyphus/|https://rsync.altlinux.org/pub/distributions/archive/sisyphus/date/2026/12/26 |' /etc/apt/sources.list.d/alt.list
grep -q "^rpm .*2026/12/26 $(uname -m) classic" /etc/apt/sources.list.d/alt.list
apt-get update
awk '/^BuildRequires:/ {print $2}' build-aux/altlinux/*.spec.in |
    grep -Ev '^(rust|rpm-|python3-module-pytest)' |
    xargs apt-get install -y pkg-config gtk4-update-icon-cache appstream
meson setup out --prefix=/usr --libdir=/usr/lib64 --libexecdir=/usr/lib --sysconfdir=/etc --buildtype=release
ninja -C out src/niri-settings
strip -o /tmp/niri-settings out/src/niri-settings
BUILD
docker cp "$c":/tmp/niri-settings "$dest"
