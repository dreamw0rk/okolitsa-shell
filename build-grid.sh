#!/usr/bin/env bash
# Run in a disposable ALT build container with NitiVala's dependencies.
set -euo pipefail
cd "$(dirname "$0")"
out=$PWD
tmp=$(mktemp -d)
tar -xzf NitiVala-source.tar.gz -C "$tmp"
cd "$tmp/NitiVala"
git apply "$out/appgrid.patch"
for dir in api services/theme services/niri services/applications services/notifications modules/launcher; do
    meson setup "$dir/build" "$dir" --prefix=/usr --libdir=lib64 --buildtype=release
    if [[ "$dir" != modules/launcher ]];then
        ninja -j4 -C "$dir/build" install
    else
        ninja -j4 -C "$dir/build" libniti-launcher-1.0.so.0.1.0
    fi
done
for path in services/applications modules/launcher; do
    lib="libniti-${path##*/}-1.0.so.0"
    strip -o "$out/$lib" "$path/build/$lib.1.0"
done
