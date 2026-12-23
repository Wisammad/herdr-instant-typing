#!/bin/sh
# Builds Herdr v0.9.5 with instant typing and puts it where your herdr is now.
set -eu
cd "$(dirname "$0")"
TAG=v0.9.5
ZIG_VERSION=0.16.0

command -v cargo >/dev/null || { echo "Rust is needed: https://rustup.rs" >&2; exit 1; }
target=$(command -v herdr) || { echo "Install Herdr $TAG first: https://herdr.dev" >&2; exit 1; }
[ "$(herdr --version)" = "herdr ${TAG#v}" ] || { echo "This patch is for Herdr $TAG, you have $(herdr --version)" >&2; exit 1; }

mkdir -p build
if [ -z "${ZIG:-}" ]; then
  case "$(uname -sm)" in
    "Darwin arm64") platform=aarch64-macos ;;
    "Darwin x86_64") platform=x86_64-macos ;;
    "Linux x86_64") platform=x86_64-linux ;;
    "Linux aarch64") platform=aarch64-linux ;;
    *) echo "No Zig download for $(uname -sm): set ZIG to a Zig $ZIG_VERSION binary" >&2; exit 1 ;;
  esac
  ZIG="$PWD/build/zig/zig"
  if [ ! -x "$ZIG" ]; then
    curl -fsS https://ziglang.org/download/index.json -o build/zig.json
    set -- $(python3 -c 'import json,sys; d=json.load(open("build/zig.json"))[sys.argv[1]][sys.argv[2]]; print(d["tarball"], d["shasum"])' "$ZIG_VERSION" "$platform")
    curl -fL "$1" -o build/zig.tar.xz
    echo "$2  build/zig.tar.xz" | shasum -a 256 -c -
    mkdir -p build/zig && tar xf build/zig.tar.xz -C build/zig --strip-components 1
  fi
fi
export ZIG

rm -rf build/herdr
git clone -q --depth 1 --branch "$TAG" https://github.com/herdrdev/herdr build/herdr
cd build/herdr
git apply ../../instant-typing.patch
cargo test --locked --bin herdr -- client:: config::
cargo build --release --locked

[ -e "$target.original" ] || cp -pP "$target" "$target.original"
cp target/release/herdr "$target.new" && mv "$target.new" "$target"
echo "Installed. Close the Herdr window (prefix, then q) and run herdr again."
echo "To go back: mv '$target.original' '$target'"
