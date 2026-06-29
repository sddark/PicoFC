#!/usr/bin/env bash
# deploy.sh -- copy the PicoFC project onto the Pico over USB.
# Run this on the Raspberry Pi (the Pico must be plugged in via USB).
#
#   ./scripts/deploy.sh            # copy project files + run main.py live
#   ./scripts/deploy.sh --install  # also fetch & copy the Microdot library
#   ./scripts/deploy.sh --boot     # copy files and reset (standalone boot)
#
# Requires: mpremote   ->  pipx install mpremote
set -euo pipefail

PORT="${PICO_PORT:-/dev/ttyACM0}"
MP="mpremote connect ${PORT}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "Using Pico at ${PORT}"

if [[ "${1:-}" == "--install" ]]; then
  echo "Fetching Microdot..."
  TMP="$(mktemp -d)"
  git clone --depth 1 https://github.com/miguelgrinberg/microdot.git "${TMP}/microdot"
  ${MP} mkdir lib 2>/dev/null || true
  ${MP} cp -r "${TMP}/microdot/src/microdot" :lib/
  rm -rf "${TMP}"
  echo "Microdot installed to :lib/microdot"
  shift || true
fi

echo "Copying project files..."
${MP} mkdir www 2>/dev/null || true
${MP} cp "${ROOT}/config.py" "${ROOT}/servo.py" "${ROOT}/controller.py" \
         "${ROOT}/mpu6050.py" "${ROOT}/main.py" :
${MP} cp "${ROOT}/www/index.html" "${ROOT}/www/style.css" "${ROOT}/www/app.js" :www/

if [[ "${1:-}" == "--boot" ]]; then
  echo "Resetting Pico for standalone boot..."
  ${MP} reset
  echo "Done. Connect your phone to the 'PicoFC' Wi-Fi and open http://192.168.4.1"
else
  echo "Running main.py live (Ctrl-C to stop)..."
  exec ${MP} run "${ROOT}/main.py"
fi
