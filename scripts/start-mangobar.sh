#!/bin/sh

bar="$HOME/.local/bin/mangobar"
[ -x "$bar" ] || exit 127

# Retry crashes while this compositor session still exists.
while [ -S "${MANGO_INSTANCE_SIGNATURE:-}" ]; do
    "$bar" && exit 0
    sleep 2
done
