#!/usr/bin/env bash
set -euo pipefail
# Use the shared/global Waybar config; never pass Mango-specific -c or -s.
# Waybar resolves ~/.config/waybar/config.jsonc and ~/.config/waybar/style.css itself.
command -v waybar >/dev/null || exit 0
exec waybar
