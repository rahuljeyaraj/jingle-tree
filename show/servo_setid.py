"""Gives the ONLY servo on the bus a new ID, then tests it: it turns about 45 deg each way and back (do this before the arms go on).

  python servo_setid.py /dev/ttyACM0 4      on the Pi, through the XIAO: the motor plugged in becomes ID 4

New ST3215 servos all answer as ID 1. Plug in one at a time: hips 1, 2, 3; waist 4, 5; head 6. The ID is saved in the servo."""
import sys, time
from scservo_sdk import PortHandler, PacketHandler, COMM_SUCCESS

PORT, NEW = sys.argv[1], int(sys.argv[2])
port = PortHandler(PORT)
ph = PacketHandler(0)
assert port.openPort() and port.setBaudRate(1_000_000)

found = [s for s in range(0, 254) if ph.ping(port, s)[1] == COMM_SUCCESS]
if len(found) != 1:
    sys.exit(f"Need exactly ONE servo on the bus, found {found}. Unplug the others.")
old = found[0]
if old != NEW:
    ph.write1ByteTxRx(port, old, 55, 0)      # unlock EEPROM
    ph.write1ByteTxRx(port, old, 5, NEW)     # write new ID
    time.sleep(0.1)
    ph.write1ByteTxRx(port, NEW, 55, 1)      # lock EEPROM (saves through power-off)
    if ph.ping(port, NEW)[1] != COMM_SUCCESS:
        sys.exit("ID change failed")
print(f"Servo ID {old} -> {NEW}")

ph.write1ByteTxRx(port, NEW, 41, 30)
ph.write2ByteTxRx(port, NEW, 46, 800)
ph.write1ByteTxRx(port, NEW, 40, 1)
ok = True
try:
    for goal in (2048, 2560, 1536, 2048):
        ph.write2ByteTxRx(port, NEW, 42, goal)
        time.sleep(3)
        p, _, _ = ph.read2ByteTxRx(port, NEW, 56)
        v, _, _ = ph.read1ByteTxRx(port, NEW, 62)
        t, _, _ = ph.read1ByteTxRx(port, NEW, 63)
        ok &= abs(p - goal) <= 10
        print(f"Goal {goal:4d} -> at {p}  {v/10:.1f}V  {t}C")
finally:
    ph.write1ByteTxRx(port, NEW, 40, 0)
    port.closePort()
print("PASS" if ok else "FAIL - position error too large")
