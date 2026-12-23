# LED bridge

Firmware for a Seeed XIAO ESP32-S3 on the Seeed Bus Servo Driver Board for XIAO.
One USB cable from the Raspberry Pi carries both the servo bus and the LED data.

```
Pi --USB--> XIAO --D6/D7 (1 Mbaud)--> servo bus (6 x ST3215)
                 --D10--------------> LED strip (WS2812B)
```

Servo packets pass straight through, so Feetech's SDK on the Pi works unchanged on the
XIAO's port (`/dev/ttyACM0`). LED frames (`'L' 'D' ...`) are picked out of the same stream
and never reach the bus. The packet format is described at the top of [`src/bridge.cpp`](src/bridge.cpp).

## Build and flash

With [PlatformIO](https://platformio.org):

```
pio run -t upload
```

On the servo board, take the "TTL Model" jumper off and leave the JP1/JP2 pads on the back open.
If the board is not found, hold the XIAO's BOOT button while plugging in the USB.

Uses the [Adafruit NeoPixel](https://github.com/adafruit/Adafruit_NeoPixel) library (LGPL-3.0), which PlatformIO downloads.
