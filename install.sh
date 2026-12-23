#!/bin/bash
# Install the program without starting it or opening any data.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
if [[ $# == 1 && "$1" == "--brew" ]]; then
  command -v brew >/dev/null || { echo "Homebrew is required for --brew." >&2; exit 1; }
  if ! brew list --versions python@3.13 >/dev/null 2>&1; then
    brew install python@3.13
  fi
  py="$(brew --prefix python@3.13)/bin/python3.13"
  destination="$HOME/Library/Application Support/Threadline/releases"
  "$py" -B tools/build.py --out "$destination"
  tap="threadline/local"
  if ! brew tap | grep -Fqx "$tap"; then
    brew tap-new "$tap"
  fi
  formula="$(brew --repository "$tap")/Formula/threadline.rb"
  if [[ -e "$formula" ]] && ! grep -q 'Browse and export long Messages conversations locally' "$formula"; then
    echo "An unrelated formula already exists at $formula" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$formula")"
  install -m 644 "$destination/threadline.rb" "$formula"
  if brew list --versions "$tap/threadline" >/dev/null 2>&1; then
    brew reinstall --formula "$tap/threadline"
  else
    brew install --formula "$tap/threadline"
  fi
  threadline --version
elif [[ $# == 0 ]]; then
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' || {
    echo "Install Python 3.9 or later, or run bash install.sh --brew." >&2; exit 1;
  }
  bin="$HOME/.local/bin"
  dest="$bin/threadline"
  if [[ -e "$dest" || -L "$dest" ]]; then
    echo "$dest already exists. Move it aside before installing." >&2
    exit 1
  fi
  mkdir -p "$bin"
  python3 -B tools/build.py >/dev/null
  install -m 700 dist/threadline.pyz "$dest"
  "$dest" --version
  echo "Run $dest demo to try it with fictional data."
  case ":$PATH:" in
    *:"$bin":*) ;;
    *) echo 'To use the short command, add export PATH="$HOME/.local/bin:$PATH" to your shell profile.' ;;
  esac
else
  echo "Usage: bash install.sh [--brew]" >&2
  exit 1
fi
