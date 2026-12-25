"""Sets the home of joint 2 (the waist, servos 4 and 5) and joint 3 (the head, servo 6): writes joints23-home.json, which tree.py counts from.

  python joints23_home.py --port /dev/ttyACM0

Motors 4, 5 and 6 go off, so you can move them by hand. Stand the waist straight (both motors), turn the star to face the front,
hold it there and press Enter: their positions are saved, and the star-front pose becomes servo 6's own middle (2048),
so the head has room to turn 120 deg each way. The old file is kept as joints23-home.json.bak. Moves nothing.
"""
import argparse, json, shutil, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = HERE / 'joints23-home.json'
IDS = (4, 5, 6)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', default='/dev/ttyACM0')
    o = ap.parse_args()
    from scservo_sdk import PortHandler, PacketHandler
    p, ph = PortHandler(o.port), PacketHandler(0)
    if not (p.openPort() and p.setBaudRate(1_000_000)): sys.exit(f'Cannot open {o.port}')

    def pos(s):
        for _ in range(4):
            v, r, _ = ph.read2ByteTxRx(p, s, 56)          # 56: present position, 0-4095
            if r == 0: return v
            p.clearPort()
        return None

    for s in IDS:
        if pos(s) is None: sys.exit(f'Servo {s} does not answer: is it plugged in, with its ID set (servo_setid.py)?')
        ph.write1ByteTxRx(p, s, 40, 0)                    # 40: torque. Off, so it can be moved by hand
    print('Motors 4, 5 and 6 are off. Stand the waist straight, turn the star to face the front, hold it there and press Enter.')
    done = threading.Event()
    threading.Thread(target=lambda: (input(), done.set()), daemon=True).start()
    while not done.is_set():
        print('\r  servo 4: %s   servo 5: %s   servo 6: %s   ' % tuple(pos(s) for s in IDS), end='', flush=True)
        time.sleep(.3)
    q = [pos(s) for s in IDS]
    if None in q: p.closePort(); sys.exit('\nA servo did not answer. Nothing saved.')
    # the head turns up to 120 deg each way from home: make "star to the front" servo 6's own middle (2048), so both ways have room.
    # 128 on torque: the present position becomes 2048, kept in the servo (as joint1.py level does). It is busy saving and may not answer.
    ph.write1ByteTxRx(p, 6, 40, 128); time.sleep(.5); p.clearPort(); ph.write1ByteTxRx(p, 6, 40, 0); time.sleep(.2)
    q[2] = pos(6)
    p.closePort()
    if q[2] is None or abs(q[2] - 2048) > 12: sys.exit(f'\nServo 6 did not take the new middle (reads {q[2]}). Nothing saved.')
    if HOME.exists(): shutil.copy(HOME, HOME.with_name(HOME.name + '.bak'))
    HOME.write_text(json.dumps({'4': q[0], '5': q[1], '6': q[2], 'made': time.strftime('%Y-%m-%d %H:%M'),
                                'note': 'servo counts: joint 2 straight in both motors; joint 3: the star looks to the front'}, indent=1))
    print(f'\nSaved {HOME.name}: servo 4 {q[0]}, servo 5 {q[1]}, servo 6 {q[2]}')


if __name__ == '__main__':
    main()
