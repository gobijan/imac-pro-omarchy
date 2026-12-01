# Keychron K3

Stock Sonix firmware (`05ac:024f`, non-Pro). Full details: [`docs/keyboard.md`](../docs/keyboard.md).

## Hardware shortcuts

Even with `options hid_apple fnmode=2` (`/etc/modprobe.d/hid_apple.conf`), the K3 intercepts **F5/F6** in firmware for backlight brightness in Mac mode.

- **`Fn + K + C` (hold 3–4 s, Mac mode):** Swap F5/F6 between backlight brightness and standard `F5`/`F6` keys (backlight flashes). Stored in flash; survives reboots and unplugging.
- **`Fn + X + L` (hold 4 s, Windows mode):** Toggle the entire `F1–F12` row between function keys and media keys.
- **`Fn + J + Z` (hold 4 s):** Factory reset (backlight flashes red; resets lighting and F5/F6 mode).

## Lighting

```bash
keyboard/k3light.py preview   # preview layout.toml in terminal
keyboard/k3light.py apply     # write layout.toml to keyboard
keyboard/k3light.py effect    # built-in effects
keyboard/k3light.py probe     # check HID communication
```
