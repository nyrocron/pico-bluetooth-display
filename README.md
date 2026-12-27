# Pico Bluetooth Display

This project aims to turn a Raspberry Pi Pico W running MicroPython into a Bluetooth display for a PC or smartphone. The client chooses a layout and sends values. The Pico W draws them on a 128 × 64 pixel OLED matrix driven by an SSD1309 controller.

**Status:** The repository contains a MicroPython SSD1309 display driver and a Python package scaffold. The host `pico-bluetooth-display` command prints a greeting. A firmware application, Bluetooth communication, layouts, and client software are not yet implemented.

## Project structure

- `src/firmware/display.py` — MicroPython framebuffer and SSD1309 display driver.
- `src/firmware/` — location for the Pico W MicroPython firmware.
- `src/pico_bluetooth_display/` — host-side Python package scaffold.

## How the display will work

1. A PC or smartphone connects to the Pico W over Bluetooth and selects a layout.
2. The layout defines data slots: places on the screen for individual values. The layout controls where and how each value appears.
3. The client sends values for one or more slots. It only needs to send the values that changed.
4. The Pico W keeps the latest value for each slot and redraws the selected layout using those values.

For example, a music layout could show a track title above an elapsed time. If the client initially sends `Night Drive` and `0:42`, then updates only the time to `0:43`, the title stays on screen. The client doesn't need to send a new image or repeat the title.

## Hardware and setup

The target hardware is a Raspberry Pi Pico W and an SSD1309-based 128 × 64 OLED module. The driver uses SPI at 8 MHz, polarity 0 and phase 0, with separate chip-select, data/command, and reset pins. Wiring and pin assignments have not been confirmed.

`SSD1309(spi, cs, dc, reset)` in `src/firmware/display.py` accepts an SPI object and pin objects, initializes the display, and provides MicroPython `framebuf.FrameBuffer` drawing methods. Draw into its 128 × 64 monochrome framebuffer and call `show()` to send the full buffer to the display. The driver requires MicroPython's `framebuf` and `time.sleep_ms`; it is not the host command or a complete firmware entry point.

The Bluetooth message format and firmware installation steps are not yet defined. The Python version in `pyproject.toml` applies to the host package, not to MicroPython on the board. Hardware operation has not been verified here.