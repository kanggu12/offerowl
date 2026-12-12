#!/bin/sh
# Install Offerowl for this user and open it. Each release carries this script with
# its own version written in, so the line below installs that release:
#
#   curl -fsSL https://github.com/kanggu12/offerowl/releases/download/vX.Y.Z/offerowl-X.Y.Z-linux-installer.sh | sh
#   curl -fsSL https://github.com/kanggu12/offerowl/releases/download/vX.Y.Z/offerowl-X.Y.Z-macos-installer.sh | sh
#
# Linux (x86-64): the one-file app as ~/.local/bin/offerowl (your files stay
# in ~/.local/share/offerowl, apart from it). macOS (Apple silicon or Intel): Offerowl.app in
# /Applications, or ~/Applications when that is not writable. Run again to update: an
# Offerowl that runs is quit first, and the new one opens.
# OFFEROWL_INSTALL_ONLY=1 installs without opening it (a script, a check).
set -eu

repo="kanggu12/offerowl"
# The release this script installs, written in by scripts/installers.sh; empty
# in the repository, where it installs the latest release.
release=""

say() { printf '%s\n' "offerowl: $*"; }
fail() { printf '%s\n' "offerowl: $*" >&2; exit 1; }

command -v curl >/dev/null 2>&1 || fail "curl is needed to download the app"

if [ -z "$release" ]; then
  # The latest release: the address its page redirects to ends in its tag.
  release=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest")
  release=${release##*/}
fi
case "$release" in
  v[0-9]*) ;;
  *) fail "no release found ($release)" ;;
esac
version=${release#v}
base="https://github.com/$repo/releases/download/$release"

apps="" new="" old=""  # macOS: the folder of the app, the new one unpacked beside it, the one before it

tidy() {  # however this script ends, what it made on the way goes
  # stopped between the two moves: the app that was there comes back
  if [ -n "$old" ] && [ -d "$old" ] && [ ! -e "$apps/Offerowl.app" ]; then mv "$old" "$apps/Offerowl.app"; fi
  for d in "$tmp" "$new" "$old"; do
    if [ -n "$d" ]; then rm -rf "$d" 2>/dev/null || :; fi
  done
}
tmp=$(mktemp -d)
trap tidy EXIT
trap 'exit 130' INT  # an exit, or the script would go on after its files are gone
trap 'exit 143' TERM

stop_running() {  # quit the Offerowl that runs, of whatever version: the new program $1 knows how
  "$1" --stop </dev/null >/dev/null || fail "Offerowl $version was not installed, and the one before it is as it was"
}

case "$(uname -s)" in
  Linux)
    case "$(uname -m)" in
      x86_64 | amd64) ;;
      *) fail "the app is built for Linux on x86-64; on $(uname -m), run it from the source (docs/INSTALL.md)" ;;
    esac
    bin="$HOME/.local/bin"
    say "downloading Offerowl $version"
    curl -fL --progress-bar -o "$tmp/app.tar.gz" "$base/offerowl-$version-linux-x64.tar.gz"
    tar -xzf "$tmp/app.tar.gz" -C "$tmp"
    mkdir -p "$bin"
    # beside the old one first, then in its place: a disk that fills up leaves the old one whole
    new="$bin/.offerowl.new"
    cp "$tmp/offerowl" "$new"
    chmod 755 "$new"
    stop_running "$new"
    mv -f "$new" "$bin/offerowl"
    say "installed: $bin/offerowl"
    case ":$PATH:" in
      *":$bin:"*) ;;
      *) say "add $bin to PATH to run it by name" ;;
    esac
    [ "${OFFEROWL_INSTALL_ONLY:-}" = "1" ] && exit 0
    say "opening the panel (Ctrl+C here stops it; run offerowl to open it again)"
    tidy  # the app takes this script's place, so nothing runs when it ends
    exec "$bin/offerowl" </dev/null  # the pipe this script came through is no input for the app
    ;;
  Darwin)
    machine=$(uname -m)
    # a terminal that runs under Rosetta says x86_64 on Apple silicon
    if [ "$(sysctl -n sysctl.proc_translated 2>/dev/null || :)" = 1 ]; then machine=arm64; fi
    case "$machine" in
      arm64) arch=arm64 ;;
      x86_64) arch=x64 ;;
      *) fail "no app for this Mac ($machine)" ;;
    esac
    apps=/Applications
    other="$HOME/Applications"
    if [ ! -w "$apps" ]; then
      other=$apps
      apps="$HOME/Applications"
      mkdir -p "$apps"
    fi
    say "downloading Offerowl $version"
    curl -fL --progress-bar -o "$tmp/app.zip" "$base/offerowl-$version-macos-$arch.zip"
    # unpacked beside its place first, then moved into it: a damaged download or a full disk leaves the old one whole
    new="$apps/.offerowl-new.$$"
    mkdir "$new"
    ditto -x -k "$tmp/app.zip" "$new" || fail "the download could not be unpacked; nothing was changed"
    stop_running "$new/Offerowl.app/Contents/MacOS/Offerowl"  # macOS opens no second copy of an app that runs: it would show the old one
    old="$apps/.offerowl-old.$$"
    if [ -e "$apps/Offerowl.app" ]; then mv "$apps/Offerowl.app" "$old"; fi
    mv "$new/Offerowl.app" "$apps/Offerowl.app"
    say "installed: $apps/Offerowl.app"
    # one Offerowl on this Mac: an older one in the other folder is what Spotlight might open
    if grep -q "io.github.kanggu12.offerowl" "$other/Offerowl.app/Contents/Info.plist" 2>/dev/null &&
      [ "$(cd "$other" && pwd -P)" != "$(cd "$apps" && pwd -P)" ]; then
      if [ -w "$other" ] && [ -w "$other/Offerowl.app" ]; then
        rm -rf "$other/Offerowl.app"
        say "removed the copy in $other"
      else
        say "another copy stays in $other: only an administrator can delete it"
      fi
    fi
    [ "${OFFEROWL_INSTALL_ONLY:-}" = "1" ] && exit 0
    open -n "$apps/Offerowl.app"  # -n: a new start, also while the system still counts the one just quit as running
    ;;
  *)
    fail "this installer is for Linux and macOS; on Windows, use the windows-installer.ps1 of the same release"
    ;;
esac
