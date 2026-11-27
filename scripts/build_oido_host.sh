#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
if [[ -n "${IVA_OIDO_SOURCE_ROOT:-}" ]]; then
  OIDO="${IVA_OIDO_SOURCE_ROOT%/}/esp32"
elif [[ -d "$APP_DIR/vendor/oido/esp32" ]]; then
  OIDO="$APP_DIR/vendor/oido/esp32"
else
  OIDO="$(cd "$APP_DIR/../vendor/oido/esp32" && pwd)"
fi
OUT="$APP_DIR/bin"
mkdir -p "$OUT"
cc -O2 -std=c11 -D_DEFAULT_SOURCE -ffp-contract=off \
  -I "$OIDO/components/tinyasr/include" \
  -I "$OIDO/components/tinyasr" \
  -o "$OUT/tasr_cli" \
  "$OIDO/host/tasr_cli.c" \
  "$OIDO/components/tinyasr/tinyasr.c" \
  "$OIDO/components/tinyasr/kernels.c" \
  "$OIDO/components/tinyasr/tinyasr_lm.c" \
  "$OIDO/components/tinyasr/tasr_nemo.c" \
  "$OIDO/components/tinyasr/tasr_seg.c" \
  -lm
file "$OUT/tasr_cli"
