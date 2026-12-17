#!/bin/sh
set -eu

region=$(slurp) || exit 0
[ -n "$region" ] || exit 0

pictures=
if command -v xdg-user-dir >/dev/null 2>&1; then
    pictures=$(xdg-user-dir PICTURES) || pictures=
fi
directory="${pictures:-$HOME/Pictures}/Screenshots"
mkdir -p "$directory"
file=$(mktemp "$directory/$(date +%F_%H-%M-%S)-XXXXXX.png")

if ! grim -g "$region" "$file"; then
    rm -f "$file"
    exit 1
fi

if command -v wl-copy >/dev/null 2>&1; then
    wl-copy --type image/png < "$file"
fi
