# Pico Bluetooth Display

This project aims to turn a Raspberry Pi Pico W running MicroPython into a Bluetooth display for a PC or smartphone. The client chooses a layout and sends values. The Pico W draws them on a 128 × 64 pixel OLED matrix driven by an SSD1309 controller.

**Status:** BLE communication and live OLED updates have been verified with a Pico W, Windows, and the wiring below.

## Project structure

- `src/firmware/display.py` — MicroPython framebuffer and SSD1309 display driver.
- `src/firmware/` — location for the Pico W MicroPython firmware.
- `src/pico_bluetooth_display/` — Windows demo.

## How the display works

1. A PC or smartphone connects to the Pico W over Bluetooth and selects a layout.
2. The layout defines data slots: places on the screen for individual values. The layout controls where and how each value appears.
3. The client sends values for one or more slots. It only needs to send the values that changed.
4. The Pico W keeps the latest value for each slot and redraws the selected layout using those values.

Each digit in a layout ID counts cells in one row, top to bottom. Slots run left to right, then down. Each cell shows a client-defined label above a centered value. Parentheses give visible value lengths; excess text is clipped on the right.

| Layout | Upper row | Lower row |
| --- | --- | --- |
| `12` (default) | 3× `a` (5) | `b c` (7 each) |
| `11` | 2× `a` (7) | 2× `b` (7) |
| `22` | 2× `a b` (3 each) | `c d` (7 each) |
| `33` | `a b c` (5 each) | `d e f` (5 each) |
| `1` | 4× `a` (3) | — |
| `21` | `a b` (7 each) | 2× `c` (7) |
| `32` | `a b c` (5 each) | `d e` (7 each) |

Labels fit 15, 7 or 5 characters in rows of one, two or three cells respectively. These IDs replace the older layouts and slots; update firmware and client together.

## Hardware and setup

The target hardware is a Raspberry Pi Pico W and an SSD1309-based 128 × 64 OLED module. The driver uses SPI at 8 MHz, polarity 0 and phase 0, with separate chip-select, data/command, and reset pins.

`SSD1309(spi, cs, dc, reset)` in `src/firmware/display.py` accepts an SPI object and pin objects, initializes the display, and provides MicroPython `framebuf.FrameBuffer` drawing methods. Draw into its 128 × 64 monochrome framebuffer and call `show()` to send the full buffer to the display. The driver requires MicroPython's `framebuf` and `time.sleep_ms`; it is not the host command or a complete firmware entry point.

The firmware uses SPI0 GP18 SCK, GP19 MOSI, GP20 OLED CS, GP21 DC and GP22 reset. GP17 is held high to deselect a BMP183 on the shared bus; GP16 is MISO for that sensor. Connect the OLED to 3V3 and ground, and set it to 4-wire SPI mode. Check your module's power requirements before connecting.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) on the Windows host and flash current Pico W MicroPython. From the repository root in PowerShell with the board attached over USB, use `uvx` to run `mpremote` without installing it into the host project, install the full `aioble` package on the board, and copy the firmware:

```powershell
uvx mpremote mip install aioble
uvx mpremote fs cp -r src/firmware :
uvx mpremote fs cp src/firmware/main.py :main.py
uvx mpremote reset
```

Keep `bluetooth.py` under `/firmware`, not at board root.

## Windows performance monitor

Run [Libre Hardware Monitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases) with its remote web server enabled on port 8085. Restrict access to localhost and check that `http://127.0.0.1:8085/data.json` returns sensor data. Enable Windows Bluetooth and run `uv run pico-bluetooth-display` from the repository root. Press Ctrl+C to disconnect. The demo connects to the first matching service without pairing; nearby clients can write to the display.

Layout `32` shows CPU, GPU and RAM usage above CPU and GPU temperatures in Celsius. The demo polls about once a second and sends only changes. `--` means the server or a recognized sensor is unavailable. The demo uses the first matching English sensor names. The new grids still need physical verification: check reconnection, switch layouts and replace long values with short ones to check clipping and stale pixels.

## BLE protocol

Service `f0b10000-7445-43ac-86ab-5caae741ea30`, characteristic `f0b10001-7445-43ac-86ab-5caae741ea30`. Subscribe to notifications first. Write one printable ASCII request with response (no newline, at most 32 bytes and within negotiated ATT payload; 20 bytes at default MTU). Wait for one notification before the next write.

| Request | Reply |
| --- | --- |
| `layouts` | `12,11,22,33,1,21,32` |
| `select 32` | `OK`, resets labels and values even on reselection |
| `slots` | `a,b,c,d,e` for `32` |
| `label a=CPU` | `OK`, changes only the label |
| `a=42%` | `OK`, updates one active value |

IDs are case-sensitive; discovery order may vary. Boot selects `12`. Values start blank and labels default to uppercase slot IDs. Omitted fields persist across writes and disconnects. `a=` clears a value; `label a=` clears its label. Firmware stores up to 16 characters after the first equals sign. Invalid requests and unknown IDs return `ERR` without changing the display.

Hardware-free tests (PowerShell, from the repository root): `$env:PYTHONPATH='src'; uv run python -m unittest discover -s tests`.