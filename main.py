# main.py -- PicoFC entry point.
#
# Brings up the Wi-Fi access point, serves the joystick web UI, streams control
# packets over a WebSocket, and runs the servo control loop with failsafe.
#
# Control packet (browser -> Pico), one text frame per update:
#     "throttle,rudder,aileron,elevator"   e.g. "0.42,-0.10,0.00,0.25"
# Telemetry (Pico -> browser), JSON, sent occasionally:
#     {"fs": 0|1, "imu": {"pitch":..,"roll":..}}   (imu only when enabled)

import asyncio
import network
import time

from microdot import Microdot, send_file
from microdot.websocket import with_websocket

import config
from controller import FlightController

try:
    from machine import Pin
    _led = Pin(config.STATUS_LED, Pin.OUT)
except Exception:
    _led = None

fc = FlightController()
app = Microdot()

# Optional IMU (Phase 3).
imu = None
if config.IMU_ENABLED:
    try:
        from mpu6050 import MPU6050
        imu = MPU6050()
        print("MPU6050 initialised")
    except Exception as e:
        print("MPU6050 init failed:", e)


def start_ap():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    if config.AP_PASSWORD:
        ap.config(essid=config.AP_SSID, password=config.AP_PASSWORD,
                  channel=config.AP_CHANNEL)
    else:
        ap.config(essid=config.AP_SSID, channel=config.AP_CHANNEL,
                  security=0)
    while not ap.active():
        time.sleep_ms(100)
    print("AP up:", config.AP_SSID, "->", ap.ifconfig()[0])
    return ap


# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
@app.route("/")
async def index(request):
    return send_file("www/index.html")


# ---------------------------------------------------------------------------
# Control WebSocket
#
# NOTE: the WebSocket and any other explicit routes MUST be registered before
# the catch-all static route below -- Microdot matches routes in registration
# order, so a catch-all defined first would swallow "/ws".
# ---------------------------------------------------------------------------
@app.route("/ws")
@with_websocket
async def control_ws(request, ws):
    print("client connected")
    frame = 0
    last_ping = ""            # echoed back for browser RTT measurement
    nch = len(config.CHANNEL_ORDER)
    rate_t0 = time.ticks_ms()
    try:
        while True:
            msg = await ws.receive()
            if msg is None:
                break
            try:
                parts = msg.split(",")
                values = [float(p) for p in parts[:nch]]
                if len(values) == nch:
                    fc.update(values)
                    fc.apply()              # low-latency: drive servos on arrival
                if len(parts) > nch:
                    last_ping = parts[nch]  # optional RTT timestamp from browser
            except (ValueError, AttributeError):
                pass  # ignore malformed frames

            # Send telemetry back roughly every ~10 frames (~3 Hz).
            frame += 1
            if frame % 10 == 0:
                await ws.send(_telemetry(last_ping))
            # Report effective receive rate every 100 packets.
            if frame % 100 == 0:
                dt = time.ticks_diff(time.ticks_ms(), rate_t0)
                print("rx rate: %.1f Hz over last 100 pkts (%.1f ms/pkt)"
                      % (100000.0 / dt, dt / 100.0))
                rate_t0 = time.ticks_ms()
    except Exception as e:
        print("ws error:", e)
    finally:
        print("client disconnected")
        fc.failsafe()


# Catch-all static file route -- MUST stay after /ws (see note above).
@app.route("/<path:path>")
async def static(request, path):
    # Only serve from www/ to avoid exposing source files.
    if ".." in path:
        return "Not found", 404
    try:
        return send_file("www/" + path)
    except OSError:
        return "Not found", 404      # e.g. browser probing /favicon.ico


def _telemetry(pong=""):
    payload = '{"fs":%d' % (1 if fc.failed else 0)
    if pong:
        payload += ',"pong":%s' % pong      # echo browser timestamp for RTT
    if imu is not None:
        p, r = imu.pitch, imu.roll
        payload += ',"imu":{"pitch":%.1f,"roll":%.1f}' % (p, r)
    return payload + "}"


# ---------------------------------------------------------------------------
# Servo control loop + LED status
# ---------------------------------------------------------------------------
async def control_loop():
    period_ms = max(1, 1000 // config.UPDATE_RATE_HZ)
    # Toggle the failsafe blink about twice a second regardless of loop rate.
    blink_every = max(1, config.UPDATE_RATE_HZ // 4)
    tick = 0
    blink = False
    while True:
        failed = fc.check_failsafe()
        if not failed:
            fc.apply()
        if imu is not None:
            try:
                imu.update()
            except Exception:
                pass
        if _led is not None:
            if failed:
                if tick % blink_every == 0:    # ~2 Hz blink in failsafe
                    blink = not blink
                    _led.value(blink)
            else:
                _led.value(1)                  # solid when armed/connected
        # Print live channel values ~5x/sec for debugging (no-op if nothing is
        # attached to the USB serial). Set config.DEBUG_STREAM = False to mute.
        if getattr(config, "DEBUG_STREAM", True) and tick % (config.UPDATE_RATE_HZ // 5) == 0:
            c = fc.command
            print("%s  thr=%.2f rud=%+.2f ail=%+.2f ele=%+.2f"
                  % ("FAILSAFE" if failed else "ARMED   ",
                     c["throttle"], c["rudder"], c["aileron"], c["elevator"]))
        tick += 1
        await asyncio.sleep_ms(period_ms)


async def main():
    start_ap()
    asyncio.create_task(control_loop())
    print("serving on port", config.HTTP_PORT)
    await app.start_server(host="0.0.0.0", port=config.HTTP_PORT)


try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()
