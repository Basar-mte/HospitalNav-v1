#!/usr/bin/env bash
# Removes the build products (rebuilt in seconds) so the folder is small to copy back.
# Never touches results_E6/.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
rm -rf "$HERE/ws/build" "$HERE/ws/install" "$HERE/ws/log"
find "$HERE" -name __pycache__ -prune -exec rm -rf {} +
du -sh "$HERE" "$HERE/results_E6"
