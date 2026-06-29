# config.py -- PicoFC configuration
# All tunable parameters live here so the rest of the code stays generic.

# ---------------------------------------------------------------------------
# Wi-Fi Access Point
# The Pico W creates its own network. Connect your phone/tablet to it, then
# browse to http://192.168.4.1
# ---------------------------------------------------------------------------
AP_SSID = "PicoFC"
AP_PASSWORD = "flythepico"   # must be >= 8 chars (WPA2). Set "" for an open net.
AP_CHANNEL = 6

# ---------------------------------------------------------------------------
# Servo / ESC pulse timing (microseconds). Standard RC values.
# ---------------------------------------------------------------------------
PWM_FREQ_HZ = 80          # servo/ESC frame rate (Hz)
PULSE_MIN_US = 1000       # full one way / throttle idle
PULSE_MID_US = 1500       # center
PULSE_MAX_US = 2000       # full other way / throttle full

# ---------------------------------------------------------------------------
# Channel map: GPIO pin + reverse flag + trim (microseconds).
# Wire each servo signal wire to the listed GPIO. Servo power comes from the
# ESC BEC / a separate 5V supply -- NOT from the Pico's 3V3.
#
# Mode-2 stick assignment in the web UI:
#   Left stick  : vertical = throttle (holds),  horizontal = rudder (springs)
#   Right stick : vertical = elevator (springs), horizontal = aileron (springs)
# ---------------------------------------------------------------------------
# A channel may add "freq": <Hz> to override PWM_FREQ_HZ (e.g. ESC vs servos).
#
# HARDWARE NOTE (resolve when the ESC/servos are connected): on the RP2040 the
# two GPIOs of a PWM "slice" SHARE one frequency. Slice = (gpio >> 1). So pins
# GP0&GP1 are slice 0, GP2&GP3 slice 1, GP6&GP7 slice 3, etc. Channels that need
# DIFFERENT frequencies must be on DIFFERENT slices. Today throttle(GP0) and
# rudder(GP1) share slice 0, so they cannot run at different rates as wired.
# Planned fix to give the ESC its own rate: move rudder GP1 -> GP6, leaving
#   throttle GP0 (slice0, ESC freq) | aileron GP2 + elevator GP3 (slice1) |
#   rudder GP6 (slice3) -- all three servos at the servo freq.
CHANNELS = {
    "throttle": {"pin": 0, "reverse": False, "trim": 0},
    "rudder":   {"pin": 1, "reverse": False, "trim": 0},
    "aileron":  {"pin": 2, "reverse": False, "trim": 0},
    "elevator": {"pin": 3, "reverse": False, "trim": 0},
}

# Order channels are streamed from the browser (must match www/app.js).
CHANNEL_ORDER = ("throttle", "rudder", "aileron", "elevator")

# ---------------------------------------------------------------------------
# Failsafe: if no control packet arrives within this window, cut throttle to
# idle and center all surfaces.
# ---------------------------------------------------------------------------
FAILSAFE_TIMEOUT_MS = 500

# How often the control loop pushes values to the servos (Hz).
UPDATE_RATE_HZ = 50

# ---------------------------------------------------------------------------
# MPU6050 IMU (Phase 3). Wire SDA->GP4, SCL->GP5, VCC->3V3, GND->GND.
# ---------------------------------------------------------------------------
IMU_ENABLED = False        # flip to True once the MPU6050 is wired (Phase 3)
IMU_I2C_ID = 0
IMU_SDA_PIN = 4
IMU_SCL_PIN = 5
IMU_ADDR = 0x68            # 0x69 if AD0 is pulled high

# Onboard LED status (Pico W onboard LED is "LED").
STATUS_LED = "LED"

# TCP port for the web server.
HTTP_PORT = 80
