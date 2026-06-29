#!/usr/bin/env bash
# phase1_check.sh -- Phase 1 validation. Run on the Raspberry Pi.
# Confirms the Pico is reachable over USB, MicroPython is the Pico W build,
# and blinks the onboard LED.
set -uo pipefail

PORT="${PICO_PORT:-/dev/ttyACM0}"
MP="mpremote connect ${PORT}"

echo "== 1) USB serial devices =="
ls -1 /dev/ttyACM* 2>/dev/null || echo "  (no /dev/ttyACM* found -- is the Pico plugged in?)"

echo
echo "== 2) mpremote sees the board =="
mpremote devs || true

echo
echo "== 3) MicroPython build (needs 'network' for Wi-Fi) =="
${MP} exec "import sys; print(sys.implementation)" || {
  echo "  REPL failed. If the board is a fresh Pico W, flash MicroPython:"
  echo "    hold BOOTSEL, plug in, copy the Pico W .uf2 onto RPI-RP2"
  exit 1
}
${MP} exec "import network; print('network OK ->', hasattr(network,'WLAN'))" \
  || echo "  WARNING: no 'network' module -- this is NOT the Pico W build."

echo
echo "== 4) Blink the onboard LED (watch the board) =="
${MP} exec "
from machine import Pin
import time
led = Pin('LED', Pin.OUT)
for _ in range(10):
    led.toggle(); time.sleep_ms(150)
led.off()
print('blink done')
"

echo
echo "Phase 1 checks complete."
