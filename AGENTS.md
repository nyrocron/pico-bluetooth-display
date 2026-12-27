# Agent guidance

## Repository scope

- Read `README.md` for the intended behavior. Check `src/pico_bluetooth_display/__init__.py` and `pyproject.toml` for the current host command and packaging configuration. The command is a placeholder, not a firmware entry point.
- Implement Pico W firmware in `src/firmware/`. Keep host code and dependencies separate in `src/pico_bluetooth_display/`. Use MicroPython-compatible APIs on the board and avoid assuming that desktop Python libraries are available there.
- Use the existing SPI SSD1309 framebuffer driver in `src/firmware/display.py` for display integration. It is not a complete firmware entry point; wiring and pin assignments remain unconfirmed.

## Display behavior

- Keep Bluetooth message handling separate from layout state and SSD1309 drawing. The client selects a layout and supplies slot values; the Pico W controls pixel placement.
- Preserve untouched slot values on partial updates. Redraw from the active layout and latest values, clearing stale pixels when a shorter value replaces a longer one.
- Keep all drawing within 128 × 64 pixels. Account for limited board memory when allocating buffers or handling frequent updates.
- Document decisions about slot identifiers, missing values, layout changes, and invalid messages alongside the protocol when it is introduced. Keep client and firmware examples consistent.

## Verification

- For state changes, test initial values, single-slot updates that preserve other slots, layout switches, and unknown slots without requiring hardware.
- For hardware changes, verify Bluetooth connection and layout selection from a PC or smartphone, then check repeated updates, text clipping, and stale pixels on the physical OLED. Report which checks were actually run.
- Update `README.md` when wiring, deployment, or protocol details are confirmed. Distinguish planned behavior from features users can run today.