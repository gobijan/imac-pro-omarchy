#!/usr/bin/env python3
"""k3light - per-key lighting for the Keychron K3 on stock firmware (USB 05ac:024f).

The stock firmware stores a "custom" layer of one RGB colour per key in the
keyboard itself, so a layout only has to be written once and survives
replugging. No firmware flashing involved.

    k3light.py preview [layout.toml]     show the layout in the terminal
    k3light.py apply   [layout.toml]     write the layout to the keyboard
    k3light.py effect  [N]               back to built-in effect N (1..19), custom layer off
    k3light.py probe   SLOT [SLOT ...]   light only these raw LED slots (mapping check)

Writing needs access to the keyboard's hidraw node (root, or a udev rule).
Undo at any time with the keyboard's factory reset: hold Fn + J + Z for 4 s.
If the keyboard stays dark, the backlight is switched off on the keyboard
itself: Fn + light key (or Fn + Tab) switches it back on.

Protocol: 64-byte HID feature reports on interface 0, as implemented by
OpenRGB's KeychronKeyboardController and seen in USB captures of the vendor
tool. A write is: 04 18 (custom layer on) / 04 13 (18 pages follow) /
18 data pages / 04 02 (end, answers with the byte sum) / 04 F0 (apply).
The lighting data is only ever written, never read: on firmware 1.17 a read
that isn't fetched to its last page leaves the keyboard ignoring commands.
Every transfer is appended to k3light.log next to this file.
"""

import argparse
import fcntl
import glob
import os
import sys
import time
import tomllib
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
VID, PID = 0x05AC, 0x024F
PAGE = 64
SLOTS = 144
LED_PAGES = 18
BLOB_SIZE = LED_PAGES * PAGE
EFFECTS_OFFSET = 0  # 20 effects x 16 bytes, then 3 empty pages
CUSTOM_OFFSET = 8 * PAGE  # 144 x (80 RR GG BB)
ACTIVE_OFFSET = 17 * PAGE  # copy of the active effect's 16 bytes
EFFECT_OFF = 0x80  # "lights off" effect; the custom layer shows on top of it
OFF_INDEX = 19  # its entry in the effect table; entries 0..18 are effects 1..19
MAX_BRIGHTNESS = 0x10
STEP_DELAY = 0.015

CMD_END = 0x02
CMD_WRITE_LED = 0x13
CMD_CUSTOM_ON = 0x18
CMD_CUSTOM_OFF = 0x19
CMD_START = 0xF0

# Effect parameters the vendor tool writes (mode, R, G, B, ..., brightness at
# [9], speed at [10], direction at [11], AA 55). Only used when the keyboard's
# own values can't be read back first.
VENDOR_EFFECTS = bytes.fromhex(
    "01ff0000000000000010 0c000000aa55 020000ff000000000010 0c000000aa55"
    "030000ff000000000010 0c000000aa55 04ff5a00000000000010 0c000000aa55"
    "050000ff000000000010 0c000000aa55 060000ff000000000010 0c000000aa55"
    "070000ff000000000010 0c000000aa55 080000ff000000000010 0c000000aa55"
    "090000ff000000000010 0c000000aa55 0a0000ff000000000010 0c000000aa55"
    "0b0000ff000000000110 0c000000aa55 0c0000ff000000000010 0c000000aa55"
    "0d0000ff000000000010 0c000000aa55 0eff9b00000000000010 10000000aa55"
    "0f0080c0000000000010 0c000000aa55 100000ff000000000010 03000000aa55"
    "110000ff000000000010 0c000000aa55 120000ff000000000010 0c000000aa55"
    "130000ff000000000010 09000000aa55 80000000000000000010 00000000aa55"
)

# Physical rows of the 75% layout: (key name, width in key units).
ROWS = [
    [("esc", 1), *[(f"f{i}", 1) for i in range(1, 13)], ("prtsc", 1), ("del", 1), ("light", 1)],
    [("grave", 1), *[(c, 1) for c in "1234567890"], ("minus", 1), ("equal", 1), ("backspace", 2), ("pgup", 1)],
    [("tab", 1.5), *[(c, 1) for c in "qwertyuiop"], ("lbracket", 1), ("rbracket", 1), ("backslash", 1.5), ("pgdn", 1)],
    [("caps", 1.75), *[(c, 1) for c in "asdfghjkl"], ("semicolon", 1), ("quote", 1), ("enter", 2.25), ("home", 1)],
    [("lshift", 2.25), *[(c, 1) for c in "zxcvbnm"], ("comma", 1), ("period", 1), ("slash", 1), ("rshift", 1.75), ("up", 1), ("end", 1)],
    [("lctrl", 1.25), ("lsuper", 1.25), ("lalt", 1.25), ("space", 6.25), ("ralt", 1), ("fn", 1), ("rctrl", 1), ("left", 1), ("down", 1), ("right", 1)],
]

# First LED slot of each row in the firmware's table (K3 map from OpenRGB).
ROW_FIRST_SLOT = [1, 18, 34, 50, 66, 81]
SLOT_GAPS = {"enter": 1}  # slot 62 sits between quote and enter (ISO '#' key)


def _build_keymap():
    keymap = {}
    for row, first in zip(ROWS, ROW_FIRST_SLOT):
        slot = first
        for name, _ in row:
            slot += SLOT_GAPS.get(name, 0)
            keymap[name] = (slot,)
            slot += 1
    # OpenRGB maps Esc to slot 143 although the row pattern suggests slot 1.
    # Drive both; a slot without an LED behind it is simply ignored.
    keymap["esc"] = (143, 1)
    return keymap


KEYMAP = _build_keymap()
LABELS = {
    "grave": "`", "minus": "-", "equal": "=", "backspace": "bksp", "lbracket": "[", "rbracket": "]",
    "backslash": "\\", "semicolon": ";", "quote": "'", "comma": ",", "period": ".", "slash": "/",
    "lshift": "shift", "rshift": "shift", "lctrl": "ctl", "rctrl": "ctl", "lsuper": "sup",
    "lalt": "alt", "ralt": "alt", "prtsc": "prt", "light": "lit", "left": "←", "down": "↓",
    "up": "↑", "right": "→", "pgup": "pgu", "pgdn": "pgd", "home": "hom",
}


class LayoutError(Exception):
    pass


# ---------------------------------------------------------------- layout ----

def parse_color(spec, palette):
    """'#rrggbb', a palette name, either optionally followed by 'NN%'."""
    parts = spec.split()
    if not parts or len(parts) > 2:
        raise LayoutError(f"bad colour {spec!r}")
    base = palette.get(parts[0], parts[0])
    if not (base.startswith("#") and len(base) == 7):
        raise LayoutError(f"unknown colour {parts[0]!r} in {spec!r}")
    try:
        rgb = [int(base[i : i + 2], 16) for i in (1, 3, 5)]
        level = float(parts[1].rstrip("%")) / 100 if len(parts) == 2 else 1.0
    except ValueError:
        raise LayoutError(f"bad colour {spec!r}") from None
    if not 0 <= level <= 1:
        raise LayoutError(f"level out of range in {spec!r}")
    return tuple(round(c * level) for c in rgb)


def load_layout(path):
    """Returns (brightness, {key name: (r, g, b)})."""
    with open(path, "rb") as f:
        doc = tomllib.load(f)
    palette = doc.get("palette", {})
    brightness = doc.get("brightness", 12)
    if not isinstance(brightness, int) or not 0 <= brightness <= MAX_BRIGHTNESS:
        raise LayoutError(f"brightness must be 0..{MAX_BRIGHTNESS}")
    colors = {}
    if "default" in doc:
        rgb = parse_color(doc["default"], palette)
        colors = {name: rgb for name in KEYMAP}
    for gname, group in doc.get("groups", {}).items():
        rgb = parse_color(group["color"], palette)
        for key in group["keys"].split():
            if key not in KEYMAP:
                raise LayoutError(f"group {gname!r}: unknown key {key!r}")
            colors[key] = rgb
    return brightness, colors


def slot_colors(colors):
    slots = [(0, 0, 0)] * SLOTS
    for key, rgb in colors.items():
        for slot in KEYMAP[key]:
            slots[slot] = rgb
    return slots


def build_blob(slots, brightness, effects=VENDOR_EFFECTS, active=OFF_INDEX):
    """The 18-page LED area: effect table, custom layer, active effect.

    `active` is the effect table entry to run. The default is the "off"
    entry, which leaves only the custom layer visible."""
    if len(effects) != 320:
        raise ValueError("effect table must be 320 bytes")
    blob = bytearray(BLOB_SIZE)
    blob[EFFECTS_OFFSET : EFFECTS_OFFSET + 320] = effects
    page = EFFECTS_OFFSET + active * 16
    blob[page + 9] = brightness
    for i, (r, g, b) in enumerate(slots):
        blob[CUSTOM_OFFSET + 4 * i : CUSTOM_OFFSET + 4 * i + 4] = bytes([0x80, r, g, b])
    blob[ACTIVE_OFFSET : ACTIVE_OFFSET + 16] = blob[page : page + 16]
    return bytes(blob)


def render(colors, out=sys.stdout):
    """Truecolor terminal sketch. LED levels are lifted so dim keys stay visible."""
    unit = 4
    for row in ROWS:
        line, used, pos = "", 0, 0.0
        for name, width in row:
            pos += width
            cells = round(pos * unit) - used
            used += cells
            r, g, b = (round(255 * (c / 255) ** 0.45) for c in colors.get(name, (0, 0, 0)))
            fg = "30" if (r * 3 + g * 6 + b) > 1100 else "97"
            label = LABELS.get(name, name)[: cells - 1]
            line += f"\x1b[48;2;{r};{g};{b};{fg}m{label:^{cells - 1}}\x1b[0m "
        out.write(line + "\n\n")


# ---------------------------------------------------------------- device ----

class DeviceError(Exception):
    pass


def _ioc(nr, size):
    return (3 << 30) | (size << 16) | (ord("H") << 8) | nr


def find_device():
    """hidraw node of the K3's interface 0. 05ac:024f is also a real Apple
    keyboard ID, so the USB strings and the 64-byte feature report must match."""
    for dev in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        hid = Path(dev, "device").resolve()
        uevent = (hid / "uevent").read_text()
        if f"HID_ID=0003:{VID:08X}:{PID:08X}" not in uevent:
            continue
        iface, usb = hid.parent, hid.parent.parent
        try:
            if (iface / "bInterfaceNumber").read_text().strip() != "00":
                continue
            if (usb / "manufacturer").read_text().strip() != "Keychron":
                continue
        except OSError:
            continue
        if bytes.fromhex("95407508b102") not in (hid / "report_descriptor").read_bytes():
            continue
        return f"/dev/{Path(dev).name}", (usb / "product").read_text().strip()
    raise DeviceError("no Keychron K3 (05ac:024f, stock firmware) found on USB")


def hand_to_user(path):
    """Under sudo, files this tool creates should still belong to the caller."""
    if "SUDO_UID" in os.environ:
        os.chown(path, int(os.environ["SUDO_UID"]), int(os.environ.get("SUDO_GID", -1)))


class K3:
    def __init__(self, path):
        try:
            self.fd = os.open(path, os.O_RDWR)
        except PermissionError:
            raise DeviceError(f"no permission for {path} - run with sudo or install the udev rule") from None
        self.t0 = time.monotonic()
        try:  # every transfer goes to k3light.log, for diagnosing a misbehaving keyboard
            self.trace = open(HERE / "k3light.log", "a")
            hand_to_user(HERE / "k3light.log")
            self.trace.write(f"--- {datetime.now():%F %T} {' '.join(sys.argv[1:])}\n")
        except OSError:
            self.trace = None

    def close(self):
        os.close(self.fd)
        if self.trace:
            self.trace.close()

    def _log(self, mark, data):
        if self.trace:
            self.trace.write(f"{(time.monotonic() - self.t0) * 1000:6.0f}ms {mark} {bytes(data).hex(' ')}\n")

    def send(self, data):
        buf = bytes([0]) + bytes(data).ljust(PAGE, b"\0")
        self._log(">", buf[1:])
        fcntl.ioctl(self.fd, _ioc(0x06, len(buf)), buf)
        time.sleep(STEP_DELAY)

    def recv(self):
        buf = bytearray(PAGE + 1)
        fcntl.ioctl(self.fd, _ioc(0x07, len(buf)), buf, True)
        self._log("<", buf[1:])
        time.sleep(STEP_DELAY)
        return bytes(buf[1:])  # byte 0 is the (unused) report number

    def request(self, cmd, pages=0):
        self.send([0x04, cmd, 0, 0, 0, 0, 0, 0, pages & 0xFF, pages >> 8])
        return self.recv()

    def command(self, cmd, pages=0):
        ack = self.request(cmd, pages)
        if ack[0] != 0x04 or ack[1] != cmd or ack[3] != 0x01:
            raise DeviceError(f"command {cmd:02x} not acknowledged: {ack[:12].hex(' ')}")
        return ack

    def sync(self):
        """Get the keyboard back to idle. A page transfer that was cut short
        leaves it waiting for the rest and deaf to commands: it hands back
        each command unprocessed (status byte 00), and every answer fetched
        uses up one of the outstanding pages. An idle keyboard answers END
        with status ff (nothing to end), after a transfer with 01."""
        for _ in range(LED_PAGES + 4):
            answer = self.request(CMD_END)
            if answer[:2] == bytes([0x04, CMD_END]) and answer[3] != 0x00:
                return
        raise DeviceError("keyboard does not process commands - replug its USB cable and try again")

    def _write_once(self, blob, custom):
        self.command(CMD_CUSTOM_ON if custom else CMD_CUSTOM_OFF)
        self.command(CMD_WRITE_LED, LED_PAGES)
        for i in range(0, BLOB_SIZE, PAGE):
            self.send(blob[i : i + PAGE])
        checksum = int.from_bytes(self.command(CMD_END)[4:8], "little")
        if checksum != sum(blob):
            raise DeviceError(f"write checksum mismatch ({checksum:#x} vs {sum(blob):#x}) - nothing applied")
        self.send([0x04, CMD_START])
        time.sleep(0.3)  # let the keyboard store the data and restart its lighting

    def write_led_area(self, blob, custom):
        """The sequence of the vendor tool. Like that tool, start over (up to
        three attempts) when the keyboard doesn't confirm a step."""
        for attempt in (1, 2, 3):
            try:
                self._write_once(blob, custom)
                break
            except DeviceError as e:
                if attempt == 3:
                    raise
                print(f"  ({e} - starting over)")
                self.sync()
        print("  written, keyboard checksum matches")


def open_keyboard():
    path, product = find_device()
    print(f"{product} at {path}")
    kb = K3(path)
    try:
        kb.sync()
    except BaseException:
        kb.close()
        raise
    return kb


def write(slots, brightness, custom, active=OFF_INDEX):
    kb = open_keyboard()
    try:
        kb.write_led_area(build_blob(slots, brightness, active=active), custom)
    finally:
        kb.close()


# -------------------------------------------------------------- commands ----

def cmd_preview(args):
    brightness, colors = load_layout(args.layout)
    render(colors)
    missing = sorted(set(KEYMAP) - set(colors))
    print(f"brightness {brightness}/{MAX_BRIGHTNESS}" + (f"   unlit: {' '.join(missing)}" if missing else ""))


def cmd_apply(args):
    brightness, colors = load_layout(args.layout)
    write(slot_colors(colors), brightness, custom=True)


def cmd_effect(args):
    """Leave the custom layer: what the vendor tool sends when a built-in
    effect is picked (custom layer off, that effect active, full brightness).
    The layout stays stored underneath."""
    if not 1 <= args.number <= OFF_INDEX:
        raise LayoutError(f"effect number must be 1..{OFF_INDEX}")
    try:
        slots = slot_colors(load_layout(HERE / "layout.toml")[1])
    except (LayoutError, OSError, tomllib.TOMLDecodeError):
        slots = [(0, 0, 0)] * SLOTS
    print(f"built-in effect {args.number}, custom layer off")
    write(slots, MAX_BRIGHTNESS, custom=False, active=args.number - 1)


def cmd_probe(args):
    slots = [(0, 0, 0)] * SLOTS
    for s in args.slots:
        if not 0 <= s < SLOTS:
            raise LayoutError(f"slot {s} out of range 0..{SLOTS - 1}")
        slots[s] = (255, 255, 255)
    print(f"lighting slots {args.slots}")
    write(slots, MAX_BRIGHTNESS, custom=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("preview", cmd_preview), ("apply", cmd_apply)):
        p = sub.add_parser(name)
        p.add_argument("layout", nargs="?", default=HERE / "layout.toml")
        p.set_defaults(fn=fn)
    p = sub.add_parser("effect")
    p.add_argument("number", nargs="?", type=int, default=8)
    p.set_defaults(fn=cmd_effect)
    p = sub.add_parser("probe")
    p.add_argument("slots", nargs="+", type=int)
    p.set_defaults(fn=cmd_probe)
    args = ap.parse_args()
    try:
        args.fn(args)
    except (LayoutError, DeviceError, OSError, tomllib.TOMLDecodeError) as e:
        sys.exit(f"k3light: {e}")


if __name__ == "__main__":
    main()
