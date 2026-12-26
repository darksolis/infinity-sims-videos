#!/usr/bin/env bash
# make.sh <out-dir> <slug>...   draws and finishes daily Shorts, two at a time; everything to upload lands in <out-dir>/release
set -euo pipefail; here="$(cd "$(dirname "$0")" && pwd)"; out="$1"; shift; mkdir -p "$out/release" "$out/ask"
for a in subscribe follow; do [ -f "$out/ask/ask-$a-site.mp4" ] || node "$here/../site-shorts/ask.mjs" $a site "$out/ask" >/dev/null; done
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c "node '$here/render.mjs' {} '$out/{}' && python3 '$here/finish.py' {} '$out/{}' '$out/ask' '$out/release'"
ls -la "$out/release"
