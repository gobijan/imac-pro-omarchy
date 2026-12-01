# Keyboard (Keychron K3)

Keychron K3 (non-Pro, stock Sonix firmware, USB `05ac:024f`, bcdDevice 1.17, US layout). Not QMK/VIA; per-key RGB uses the vendor HID feature-report protocol (same as OpenRGB's `KeychronKeyboardController`). Layouts are stored in flash and survive reboots and unplugging.

## Usage

[`keyboard/k3light.py`](../keyboard/k3light.py) (Python stdlib only) applies [`keyboard/layout.toml`](../keyboard/layout.toml):

```bash
keyboard/k3light.py preview   # render layout.toml in terminal
keyboard/k3light.py apply     # write layout to keyboard
keyboard/k3light.py effect    # switch to a built-in effect
keyboard/k3light.py probe     # check that the keyboard responds
```

Current layout: monochrome white brightness tiers (letters/digits/arrows 100%, punctuation 55%, modifiers/F1–F4/F9–F12 30%, F5–F8/nav 15%), coral Esc, teal Enter, global brightness 16.

## Install (udev rule)

```bash
./install.sh keyboard         # install udev rule + apply layout (not part of `all`)
./install.sh keyboard-stock   # remove udev rule (lighting stays in flash)
```

Installs [`70-keychron-k3.rules`](../config/etc/udev/rules.d/70-keychron-k3.rules) to tag the K3's hidraw nodes `uaccess` (matching manufacturer `"Keychron"` to avoid real Apple `05ac:024f` keyboards).

## Hardware quirks & traps

- **F5/F6 intercepted by firmware:** Even with `hid_apple fnmode=2`, Mac mode intercepts F5/F6 for keyboard backlight. Hold **`Fn + K + C`** (3–4 s, backlight flashes) to make plain `F5`/`F6` send real function keys and move brightness to `Fn + F5`/`F6`. Persists in flash across reboots and unplugging. In Windows mode, **`Fn + X + L`** (4 s) toggles the full F-row.
- **Light key / `Fn + Tab`:** Turns the backlight off; brightness keys may stop responding on custom layouts. Run `keyboard/k3light.py apply` to restore.
- **Never read lighting back (`04 12`):** An incomplete read wedges command handling (`04 xx 00 00`) until all 18 pages are drained. `k3light.py` never reads; it sends END (`04 02`) until status is non-zero (`ff` idle, `01` post-transfer), then writes.
- **Factory reset:** **`Fn + J + Z`** (4 s, flashes red). Resets custom lighting and the F5/F6 toggle.
- **Debug log:** Every transfer is logged to `keyboard/k3light.log` (gitignored).
- **No SonixQMK:** Only available for K3 V2 optical ISO, drops Bluetooth, and the archived flasher warns of bricking risk.
