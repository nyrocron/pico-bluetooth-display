# Pico Bluetooth Display

This project aims to turn a Raspberry Pi Pico W running MicroPython into a Bluetooth display for a PC or smartphone. The client chooses a layout and sends values. The Pico W draws them on a 128 × 64 pixel OLED matrix driven by an SSD1309 controller.

**Status:** The repository contains a Python package scaffold. Its `pico-bluetooth-display` command prints a greeting. Firmware, Bluetooth communication, display support, and client software are not yet implemented.

## Project structure

- `src/firmware/` — planned location for the Pico W MicroPython firmware.
- `src/pico_bluetooth_display/` — host-side Python package scaffold.

## How the display will work

1. A PC or smartphone connects to the Pico W over Bluetooth and selects a layout.
2. The layout defines data slots: places on the screen for individual values. The layout controls where and how each value appears.
3. The client sends values for one or more slots. It only needs to send the values that changed.
4. The Pico W keeps the latest value for each slot and redraws the selected layout using those values.

For example, a music layout could show a track title above an elapsed time. If the client initially sends `Night Drive` and `0:42`, then updates only the time to `0:43`, the title stays on screen. The client doesn't need to send a new image or repeat the title.

## Hardware and setup

The target hardware is a Raspberry Pi Pico W and an SSD1309-based 128 × 64 OLED module. The display interface, pin assignments, Bluetooth message format, and firmware installation steps are not yet defined. The Python version in `pyproject.toml` applies to the host package, not to MicroPython on the board.