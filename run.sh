#!/usr/bin/env bash
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
if [ ! -f "assets/heroes.png" ]; then
    python3 generate_assets.py
fi
if [ "$1" = "--window" ]; then
    exec python3 main.py
fi
# Mode bureau transparent par défaut (GTK3 + Cairo via XWayland)
export GDK_BACKEND=x11
exec python3 desktop_overlay.py
