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

For example, a music layout could show a track title above an elapsed time. If the client initially sends `Night Drive` and `0:42`, then updates only the time to `0:43`, the title stays on screen. The client doesn't need to send a new image or repeat the title.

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

Keep `bluetooth.py` under `/firmware`, not at board root. Enable Windows Bluetooth and run `uv run pico-bluetooth-display` from the repository root; uv prepares the host environment and dependencies using Python 3.11 or newer. The demo connects to the first matching service without pairing. The connection is unauthenticated: nearby clients can write to the display. Expect `Night Drive` and a changing timer. Press Ctrl+C to disconnect. For hardware verification, also check reconnection and replace a long title with a short one to check clipping and stale pixels.

## BLE protocol

Service `f0b10000-7445-43ac-86ab-5caae741ea30`, characteristic `f0b10001-7445-43ac-86ab-5caae741ea30`. Subscribe to notifications first. Write one printable ASCII request with response (no newline, at most 32 bytes and within negotiated ATT payload; 20 bytes at default MTU). Wait for one notification before the next write.

| Request | Reply |
| --- | --- |
| `layouts` | `music,status` |
| `select music` | `OK`, clears all values even on reselection |
| `slots` | `title,time` for music or `name,value` for status |
| `title=Night Drive` | `OK`, updates one active slot |

IDs are case-sensitive; the order of returned layouts and slots may vary. Boot starts with blank music slots. Omitted slots retain their values across writes and disconnects. `title=` clears the title. Values after the first equals sign are clipped to 16 characters. Invalid requests and unknown IDs return `ERR` without changing the display.

Hardware-free tests (PowerShell, from the repository root): `$env:PYTHONPATH='src'; uv run python -m unittest discover -s tests`.