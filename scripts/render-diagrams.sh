#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
for src in "$root"/docs/diagrams/source/*.dot; do
  base="${src%.dot}"
  outbase="$root/docs/diagrams/$(basename "$base")"
  dot -Tsvg "$src" -o "${outbase}.svg"
  dot -Tpng -Gdpi=180 "$src" -o "${outbase}.png"
done
