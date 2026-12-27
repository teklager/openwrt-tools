#!/usr/bin/env bash
# Build firmware locally; this script never connects to or flashes a device.
set -euo pipefail
umask 077
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
case ${1:-} in
    -h|--help) echo 'Usage: ./build.sh ax820|ax880'; echo 'Optional: EXTRA_PACKAGES="package names" ./build.sh ax880'; exit 0 ;;
    ax820|ax880) MODEL=$1 ;;
    *) echo 'Usage: ./build.sh ax820|ax880' >&2; exit 2 ;;
esac
[[ $# == 1 ]] || { echo 'Expected exactly one device name' >&2; exit 2; }
source "$ROOT/devices/$MODEL/release.conf"
EXTRA_PACKAGES=${EXTRA_PACKAGES:-}
for package in $EXTRA_PACKAGES; do
    [[ $package =~ ^[a-zA-Z0-9][a-zA-Z0-9+_.-]*$ ]] || { echo "Invalid extra package: $package" >&2; exit 1; }
done
for tool in curl sha256sum tar zstd make python3 flock; do
    command -v "$tool" >/dev/null || { echo "Missing dependency: $tool" >&2; exit 1; }
done
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo 'Requires Linux x86_64' >&2; exit 1; }
mkdir -p "$ROOT/cache" "$ROOT/build/$MODEL" "$ROOT/dist/$MODEL/$VERSION"
exec 9>"$ROOT/build/$MODEL.lock"
flock -n 9 || { echo "Another $MODEL build is running" >&2; exit 1; }
NAME="openwrt-imagebuilder-$VERSION-${TARGET//\//-}.Linux-x86_64"
ARCHIVE="$NAME.tar.zst"
# Serialize cache writes if device profiles later share a target.
exec 8>"$ROOT/cache/$ARCHIVE.lock"
flock 8
if [[ ! -f "$ROOT/cache/$ARCHIVE" ]]; then
    curl --fail --location --retry 3 "https://downloads.openwrt.org/releases/$VERSION/targets/$TARGET/$ARCHIVE" -o "$ROOT/cache/$ARCHIVE.part"
    mv "$ROOT/cache/$ARCHIVE.part" "$ROOT/cache/$ARCHIVE"
fi
printf '%s  %s\n' "$BUILDER_SHA256" "$ROOT/cache/$ARCHIVE" | sha256sum -c -
flock -u 8
WORK=$(mktemp -d "$ROOT/build/$MODEL/$VERSION.XXXXXXXX")
OUT="$ROOT/dist/$MODEL/$VERSION/$(basename "$WORK")"
mkdir -p "$OUT"
tar --zstd -xf "$ROOT/cache/$ARCHIVE" -C "$WORK"
cp -a "$ROOT/devices/$MODEL/files" "$WORK/files"
cp "$ROOT/devices/$MODEL/release.conf" "$ROOT/build.sh" "$ROOT/scripts/verify-image.py" "$OUT/"
cp -a "$WORK/files" "$OUT/files"
printf 'MODEL=%q\nEXTRA_PACKAGES=%q\n' "$MODEL" "$EXTRA_PACKAGES" > "$OUT/build-options.sh"
(
    umask 022
    cd "$WORK/$NAME"
    make image PROFILE="$PROFILE" EXTRA_IMAGE_NAME="teklager-$(date -u +%F)" \
        FILES="$WORK/files" BIN_DIR="$OUT" PACKAGES="$BASE_PACKAGES $EXTRA_PACKAGES" \
        DISABLED_SERVICES='firewall odhcpd dnsmasq'
) 2>&1 | tee "$OUT/build.log"
python3 "$ROOT/scripts/verify-image.py" "$WORK/$NAME" "$OUT" "$VERSION" \
    "$BOARD" "$TARGET" "$PROFILE" "$IMAGE_FORMAT" "$COMPAT_VERSION" "$REQUIRED_PACKAGES" | tee "$OUT/validation.txt"
(
    cd "$OUT"
    shopt -s nullglob
    artifacts=(*.bin *.ubi *.manifest)
    [[ ${#artifacts[@]} -gt 0 ]]
    sha256sum "${artifacts[@]}" > SHA256SUMS
)
printf 'Build complete: %s\n' "$OUT"
printf 'Read the device notes and perform hardware validation before deployment.\n'
