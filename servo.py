# servo.py -- minimal RC servo / ESC PWM driver for MicroPython (RP2040).
#
# Drives a standard hobby servo or ESC: 50 Hz frame, 1000-2000 us pulse.
# Pulse width is set precisely with PWM.duty_ns() so timing does not depend on
# integer duty-cycle rounding.

from machine import Pin, PWM

import config


class Servo:
    """A single PWM output channel (servo or ESC)."""

    def __init__(self, pin, reverse=False, trim_us=0,
                 freq=config.PWM_FREQ_HZ,
                 min_us=config.PULSE_MIN_US,
                 mid_us=config.PULSE_MID_US,
                 max_us=config.PULSE_MAX_US):
        self._pwm = PWM(Pin(pin))
        self._pwm.freq(freq)
        self._reverse = reverse
        self._trim_us = trim_us
        self._min_us = min_us
        self._mid_us = mid_us
        self._max_us = max_us
        self.write_us(mid_us)

    def write_us(self, pulse_us):
        """Set the raw pulse width in microseconds (clamped to min/max)."""
        pulse_us = self._clamp(pulse_us + self._trim_us, self._min_us, self._max_us)
        self._pwm.duty_ns(int(pulse_us * 1000))

    def write_norm(self, value):
        """Set output from a normalized value in [-1.0, 1.0] (0 = center)."""
        if self._reverse:
            value = -value
        value = self._clamp(value, -1.0, 1.0)
        if value >= 0:
            pulse = self._mid_us + value * (self._max_us - self._mid_us)
        else:
            pulse = self._mid_us + value * (self._mid_us - self._min_us)
        self.write_us(pulse)

    def write_throttle(self, value):
        """Set throttle from [0.0, 1.0] (0 = idle/min, 1 = full)."""
        if self._reverse:
            value = 1.0 - value
        value = self._clamp(value, 0.0, 1.0)
        self.write_us(self._min_us + value * (self._max_us - self._min_us))

    def center(self):
        self.write_us(self._mid_us)

    def idle(self):
        self.write_us(self._min_us)

    def deinit(self):
        self._pwm.deinit()

    @staticmethod
    def _clamp(v, lo, hi):
        return lo if v < lo else hi if v > hi else v
