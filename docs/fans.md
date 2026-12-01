# Fans (`t2fanrd-quiet`)

## Problem

Omarchy's stock `t2fanrd` reads `fan*_min` (1100 rpm) from `/sys/bus/acpi/devices/APP0001:00/` and never drops below it, even at ~40 °C idle. The SMC rejects writes to `fan*_min` (`EIO`), but accepts lower speeds in manual mode (`fan*_manual=1`, `fan*_output=800`).

At 800 rpm idle (below Apple's 1100 rpm floor), CPU package sits at ~45 °C and GPU edge at ~37 °C — well below the 55 °C ramp start. Stopping `t2fanrd` hands control back to SMC (`fan*_manual=0`).

## What `./install.sh fans` builds

Builds [GnomedDev/t2fanrd](https://github.com/GnomedDev/t2fanrd) at commit `48baf96` with [`patches/t2fanrd-quiet.patch`](../patches/t2fanrd-quiet.patch):

- **`min_speed` override:** Configurable per-fan floor (`800` rpm in [`config/etc/t2fand-quiet.conf`](../config/etc/t2fand-quiet.conf)); keeps Omarchy's 55–75 °C / 2500 rpm ramp.
- **GPU temperature sensor:** Upstream hardcodes `/sys/class/drm/card0`, missing the iMac Pro's Vega on `card1`. Patch scans `card[0-9]` and tracks `max(CPU package, GPU edge)`.
- **Resume fix:** SMC resets `fan*_manual=0` on suspend. Patch re-asserts manual mode on every write (at least every 30 s).

## Installed files (update-safe)

Nothing overwrites pacman-owned files, so system and Omarchy updates leave it untouched:

| File | Purpose |
|---|---|
| `/usr/local/bin/t2fanrd-quiet` | Patched daemon binary |
| `/etc/systemd/system/t2fanrd.service` | Overrides package unit under the same service name |
| `/etc/t2fand-quiet.conf` | Fan curve + `min_speed=800` (leaves `/etc/t2fand.conf` untouched) |

Keep Omarchy's `t2fanrd` package installed (not in public repos; required to revert to stock).

## Install & undo

```bash
./install.sh fans         # build and enable t2fanrd-quiet
./install.sh fans-stock   # remove overrides and restart stock t2fanrd (1100 rpm floor)
./check.sh                # verify quiet build is active
```
