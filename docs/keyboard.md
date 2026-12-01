# Keyboard lighting

## Keychron K3 on stock firmware

The keyboard on this desk is a Keychron K3 (non-Pro) on Keychron's own Sonix
firmware: USB `05ac:024f`, product string "Keychron K3", bcdDevice 1.17, US
layout. It is not QMK or VIA, so neither of those tools can set its lights.
Per-key colours go through the vendor's HID feature-report protocol, the same
one OpenRGB's `KeychronKeyboardController` uses. The keyboard stores what it
receives, so a layout survives unplugging and reboots.

[`keyboard/k3light.py`](../keyboard/k3light.py) speaks that protocol with
Python's standard library only:

```bash
keyboard/k3light.py preview     # show keyboard/layout.toml in the terminal, touches nothing
keyboard/k3light.py apply       # write it to the keyboard
keyboard/k3light.py effect      # one of the keyboard's built-in effects instead
keyboard/k3light.py probe       # check that the keyboard answers
```

## The layout

[`keyboard/layout.toml`](../keyboard/layout.toml) holds a palette and groups
of keys. Each group gets a colour, optionally with a level (`"white 55%"`).
Keys in no group stay dark. The current layout is white throughout, with the
structure in brightness tiers: letters, digits and arrows at 100 %,
punctuation at 55 %, modifiers and the F-row at 30 %, F5–F8 and the navigation
block at 15 %. Only two keys have a colour: Esc in coral (cancel) and Enter
in teal (confirm). Global brightness is at its maximum, 16.

After editing it, `keyboard/k3light.py preview` shows the result, and
`keyboard/k3light.py apply` writes it.

## Without sudo

The K3's hidraw nodes belong to root. `./install.sh keyboard` installs
[`70-keychron-k3.rules`](../config/etc/udev/rules.d/70-keychron-k3.rules),
which tags them `uaccess`, so the logged-in user can write them, and then
applies the layout once. `05ac:024f` is also the ID of a real Apple keyboard;
the rule and the tool both check for the manufacturer string "Keychron" to
tell them apart. `./install.sh keyboard-stock` removes the rule; the lights
stay as they are. The step is not part of `all`, since the keyboard is not
always plugged in.

## Traps

- **The light key.** Fn + the light key (or Fn + Tab) turns the backlight off.
  After the first `apply`, pressing the light key left the keyboard dark and
  the brightness keys did nothing. `keyboard/k3light.py apply` brings the
  layout back.
- **Never read the lighting data back.** A read (`04 12`) not fetched to its
  last page leaves the keyboard handing every command back unprocessed
  (`04 xx 00 00`) until 18 answers in total have been fetched; once it stayed
  like that for hours. The tool therefore never reads: it sends END (`04 02`)
  until the answer has a non-zero status, then writes. An idle keyboard
  answers END with status `ff`, not `01`; `01` only comes after a transfer.
- **No factory backup.** The first write replaced the stock lighting data.
  Fn + J + Z held for 4 seconds is the factory reset (the backlight flashes
  red).

Every transfer is appended to `keyboard/k3light.log` (not in git). When a
write misbehaves, that file shows what the keyboard answered.

## Not done

Flashing SonixQMK was looked at and set aside: there is only a build for the
K3 V2 optical ISO, it disables Bluetooth, and the flasher's repository is
archived with a warning that it can brick keyboards.
