#!/bin/sh
set -eu
picker="${XDG_CONFIG_HOME:-$HOME/.config}/mango/wallpaper-picker"
if qs ipc -p "$picker" call picker close >/dev/null 2>&1; then
    exit 0
fi
exec qs --no-duplicate --path "$picker"
