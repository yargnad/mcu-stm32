"""
elemental_producer.py — simple serial producer for ELEMENTAL_BUS frames

This can be used on a development machine for testing a host bench or adapted to the MCU using HAL/driver calls.
Usage (host emulate MCU):
    python tools/elemental_producer.py --serial COM5 --rate 115200 --hz 30
"""

import argparse
import serial
import struct
import time
import random

SYNC = b"\xaa\x55"
MSG_TYPE = 0x20


def crc16_ccitt(data: bytes, crc: int = 0xFFFF) -> int:
    for b in data:
        crc ^= (b << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def make_elemental_frame(seq, ts_ms, earth, air, water, fire):
    payload = struct.pack('<bbbb', earth, air, water, fire)
    hdr = struct.pack('<BHHI', MSG_TYPE, seq & 0xFFFF, len(payload), ts_ms)
    crc = crc16_ccitt(hdr[0:] + payload)
    # frame: SYNC + type + seq + len + ts + payload + crc
    frame = SYNC + hdr + payload + struct.pack('<H', crc)
    return frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--serial', required=True)
    parser.add_argument('--baud', default=115200, type=int)
    parser.add_argument('--hz', default=30, type=int)
    args = parser.parse_args()

    ser = serial.Serial(args.serial, args.baud, timeout=1)

    seq = 0
    try:
        while True:
            # simple random element values or a slowly changing sine
            earth = int(64 * (1.0 + (time.time() % 4) / 4.0)) - 127
            # small random jitter
            air = random.randint(-16, 16)
            water = random.randint(-127, 127)
            fire = random.randint(-127, 127)
            ts_ms = int(time.time() * 1000)
            frame = make_elemental_frame(seq, ts_ms, earth, air, water, fire)
            ser.write(frame)
            seq = (seq + 1) & 0xFFFF
            time.sleep(1.0 / args.hz)
    except KeyboardInterrupt:
        print('Done')


if __name__ == '__main__':
    main()
