# imu_test.py -- Phase 3: verify the MPU6050 over I2C.
# Run live from the Pi:   mpremote connect /dev/ttyACM0 run scripts/imu_test.py
# Tilt the board and watch pitch/roll track. Gyro should read ~0 at rest.

from machine import I2C, Pin
import time
import config

i2c = I2C(config.IMU_I2C_ID, sda=Pin(config.IMU_SDA_PIN), scl=Pin(config.IMU_SCL_PIN))
found = i2c.scan()
print("I2C scan:", [hex(a) for a in found])
if config.IMU_ADDR not in found:
    raise SystemExit("MPU6050 (0x%02x) not found -- check wiring (SDA=GP%d, SCL=GP%d)."
                     % (config.IMU_ADDR, config.IMU_SDA_PIN, config.IMU_SCL_PIN))

from mpu6050 import MPU6050
print("Calibrating gyro -- keep the board still...")
imu = MPU6050(i2c=i2c)
print("Done. Tilt the board (Ctrl-C to stop).")

while True:
    imu.update()
    ax, ay, az, gx, gy, gz = imu.read()
    print("pitch %6.1f  roll %6.1f  | accel % .2f % .2f % .2f  gyro % .1f % .1f % .1f"
          % (imu.pitch, imu.roll, ax, ay, az, gx, gy, gz))
    time.sleep_ms(100)
