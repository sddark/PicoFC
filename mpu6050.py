# mpu6050.py -- minimal MPU6050 IMU driver for MicroPython (Phase 3).
#
# Reads accelerometer + gyro, and maintains pitch/roll via a complementary
# filter. Wire SDA->GP4, SCL->GP5, VCC->3V3, GND->GND (see config.py).

import math
import time

from machine import I2C, Pin

import config

# Register map
_PWR_MGMT_1 = 0x6B
_SMPLRT_DIV = 0x19
_CONFIG = 0x1A
_GYRO_CONFIG = 0x1B
_ACCEL_CONFIG = 0x1C
_ACCEL_XOUT_H = 0x3B
_WHO_AM_I = 0x75

# Sensitivity for the default +/-2g and +/-250 deg/s ranges.
_ACCEL_SCALE = 16384.0      # LSB/g
_GYRO_SCALE = 131.0         # LSB/(deg/s)


class MPU6050:
    def __init__(self, i2c=None, addr=config.IMU_ADDR):
        if i2c is None:
            i2c = I2C(config.IMU_I2C_ID,
                      sda=Pin(config.IMU_SDA_PIN),
                      scl=Pin(config.IMU_SCL_PIN))
        self.i2c = i2c
        self.addr = addr
        self.pitch = 0.0
        self.roll = 0.0
        self._last = time.ticks_us()
        self._gyro_bias = (0.0, 0.0, 0.0)
        self._init_device()
        self.calibrate_gyro()

    def _init_device(self):
        who = self.i2c.readfrom_mem(self.addr, _WHO_AM_I, 1)[0]
        if who not in (0x68, 0x70, 0x71, 0x72, 0x73, 0x98):
            print("MPU6050 WHO_AM_I unexpected: 0x%02x" % who)
        self.i2c.writeto_mem(self.addr, _PWR_MGMT_1, b"\x00")  # wake
        time.sleep_ms(50)
        self.i2c.writeto_mem(self.addr, _SMPLRT_DIV, b"\x07")  # 1 kHz/8
        self.i2c.writeto_mem(self.addr, _CONFIG, b"\x03")      # DLPF ~44 Hz
        self.i2c.writeto_mem(self.addr, _GYRO_CONFIG, b"\x00")  # +/-250 dps
        self.i2c.writeto_mem(self.addr, _ACCEL_CONFIG, b"\x00")  # +/-2 g

    def _read_raw(self):
        d = self.i2c.readfrom_mem(self.addr, _ACCEL_XOUT_H, 14)

        def s16(hi, lo):
            v = (d[hi] << 8) | d[lo]
            return v - 65536 if v >= 32768 else v

        ax = s16(0, 1) / _ACCEL_SCALE
        ay = s16(2, 3) / _ACCEL_SCALE
        az = s16(4, 5) / _ACCEL_SCALE
        # bytes 6-7 are temperature (skipped)
        gx = s16(8, 9) / _GYRO_SCALE
        gy = s16(10, 11) / _GYRO_SCALE
        gz = s16(12, 13) / _GYRO_SCALE
        return ax, ay, az, gx, gy, gz

    def calibrate_gyro(self, samples=200):
        """Average the gyro at rest to remove bias. Keep the board still."""
        sx = sy = sz = 0.0
        for _ in range(samples):
            _, _, _, gx, gy, gz = self._read_raw()
            sx += gx; sy += gy; sz += gz
            time.sleep_ms(3)
        self._gyro_bias = (sx / samples, sy / samples, sz / samples)
        self._last = time.ticks_us()

    def read(self):
        ax, ay, az, gx, gy, gz = self._read_raw()
        bx, by, bz = self._gyro_bias
        return ax, ay, az, gx - bx, gy - by, gz - bz

    def update(self):
        """Update pitch/roll with a complementary filter. Call regularly."""
        ax, ay, az, gx, gy, gz = self.read()
        now = time.ticks_us()
        dt = time.ticks_diff(now, self._last) / 1_000_000
        self._last = now
        if dt <= 0 or dt > 0.5:
            dt = 0.0

        # Accelerometer angle estimate (degrees).
        acc_pitch = math.degrees(math.atan2(-ax, math.sqrt(ay * ay + az * az)))
        acc_roll = math.degrees(math.atan2(ay, az))

        # Complementary filter: trust gyro short-term, accel long-term.
        a = 0.98
        self.pitch = a * (self.pitch + gy * dt) + (1 - a) * acc_pitch
        self.roll = a * (self.roll + gx * dt) + (1 - a) * acc_roll
        return self.pitch, self.roll
