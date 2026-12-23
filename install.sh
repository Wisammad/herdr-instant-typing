#!/bin/sh
# Downloads Herdr 0.9.5 with instant typing and puts it where your herdr is now.
set -eu
cd "$(dirname "$0")"
RELEASE=v1.0.0

target=$(command -v herdr) || { echo "Install Herdr 0.9.5 first: https://herdr.dev" >&2; exit 1; }
[ "$("$target" --version)" = "herdr 0.9.5" ] || { echo "This is for Herdr 0.9.5, you have $("$target" --version)" >&2; exit 1; }
case "$(uname -sm)" in
  "Darwin arm64") name=herdr-macos-aarch64 ;;
  "Darwin x86_64") name=herdr-macos-x86_64 ;;
  "Linux x86_64") name=herdr-linux-x86_64 ;;
  "Linux aarch64") name=herdr-linux-aarch64 ;;
  *) echo "No download for $(uname -sm): use ./build.sh" >&2; exit 1 ;;
esac
if command -v sha256sum >/dev/null; then sum() { sha256sum "$1"; }; else sum() { shasum -a 256 "$1"; }; fi

wanted=$(awk -v name="$name" '$2 == name { print $1 }' SHA256SUMS)
current=$(sum "$target" | cut -d' ' -f1)
[ "$current" != "$wanted" ] || { echo "Already installed."; exit 0; }

new="$target.new"
trap 'rm -f "$new"' EXIT
curl -fsSL "https://github.com/Wisammad/herdr-instant-typing/releases/download/$RELEASE/$name" -o "$new"
[ "$(sum "$new" | cut -d' ' -f1)" = "$wanted" ] || { echo "The download does not match its checksum, nothing was changed" >&2; exit 1; }
chmod 755 "$new"
[ "$("$new" --version)" = "herdr 0.9.5" ] || { echo "The download does not run here, nothing was changed" >&2; exit 1; }
[ -e "$target.original" ] || cp -pP "$target" "$target.original"
mv "$new" "$target"
echo "Installed. Close the Herdr window (prefix, then q) and run herdr again."
