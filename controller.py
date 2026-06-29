# controller.py -- channel state, stick->servo mixing, and failsafe.
#
# The web client streams normalized stick values; this module holds the latest
# command, maps it onto the physical servo outputs, and forces a safe state if
# commands stop arriving (failsafe).

import time

from servo import Servo
import config


class FlightController:
    def __init__(self):
        # Build one Servo per configured channel.
        self._servos = {}
        for name in config.CHANNEL_ORDER:
            ch = config.CHANNELS[name]
            self._servos[name] = Servo(ch["pin"], reverse=ch["reverse"],
                                       trim_us=ch["trim"],
                                       freq=ch.get("freq", config.PWM_FREQ_HZ))

        # Latest normalized command. Throttle is 0..1; surfaces are -1..1.
        self._cmd = {name: (0.0 if name == "throttle" else 0.0)
                     for name in config.CHANNEL_ORDER}
        self._last_update = time.ticks_ms()
        self.failed = True            # start in failsafe until first packet
        self.apply()

    def update(self, values):
        """Store a fresh command. `values` is an iterable matching CHANNEL_ORDER."""
        for name, v in zip(config.CHANNEL_ORDER, values):
            self._cmd[name] = v
        self._last_update = time.ticks_ms()
        self.failed = False

    def apply(self):
        """Push the current command to the servos."""
        for name in config.CHANNEL_ORDER:
            v = self._cmd[name]
            if name == "throttle":
                self._servos[name].write_throttle(v)
            else:
                self._servos[name].write_norm(v)

    def failsafe(self):
        """Force the safe state: throttle idle, surfaces centered."""
        for name in config.CHANNEL_ORDER:
            self._cmd[name] = 0.0
        for name, servo in self._servos.items():
            if name == "throttle":
                servo.idle()
            else:
                servo.center()
        self.failed = True

    def check_failsafe(self):
        """Engage failsafe if no command has arrived within the timeout.
        Returns True if currently in the failed state."""
        age = time.ticks_diff(time.ticks_ms(), self._last_update)
        if age > config.FAILSAFE_TIMEOUT_MS:
            if not self.failed:
                self.failsafe()
            return True
        return self.failed

    @property
    def command(self):
        return self._cmd
