# ap_test.py -- Phase 1 throwaway: bring up the Wi-Fi AP only (no web server).
# Run live from the Pi:   mpremote connect /dev/ttyACM0 run scripts/ap_test.py
# Then check your phone's Wi-Fi list for the 'PicoFC' network and join it.

import network
import time

SSID = "PicoFC"
PASSWORD = "flythepico"   # >= 8 chars

ap = network.WLAN(network.AP_IF)
ap.active(True)
ap.config(essid=SSID, password=PASSWORD, channel=6)

while not ap.active():
    time.sleep_ms(100)

print("AP active:", SSID)
print("IP address:", ap.ifconfig()[0])   # expect 192.168.4.1
print("Join '%s' from your phone, then Ctrl-C here when done." % SSID)

while True:
    time.sleep(1)
