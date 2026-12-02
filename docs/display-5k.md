# Native 5K display

## Why stock Linux runs at 4K

The 5120×2880 panel is two 2560×2880 tiles on separate internal DP links (`eDP-1` left, `DP-1` right). Apple's firmware exposes only single-link compatibility EDID up to 3840×2160, which the panel upscales 1.33×.

## How the fix works

[MarkPronkin/imac5k-universal-linux-patcher](https://github.com/MarkPronkin/imac5k-universal-linux-patcher) (pinned submodule at commit `37eef00`, 0.3.1-alpha) builds a patched `amdgpu` kernel module (`amdgpu.tiled_stitch=1`) that wakes, stitches, and genlocks both tiles into a single 5120×2880 output:

- Trains the second tile in DP (not eDP) mode on Vega/DCE 12.
- Adds per-frame CRTC reset for DCE 12 genlock.
- Requires 10 bpc (`bitdepth = 10`) for tiles to latch.
- Only touches `drivers/gpu/drm/amd/`; downloads matching kernel.org source (SHA-256 verified), applies with `--fuzz=0`, checks vermagic, backs up stock `amdgpu.ko.zst`. Supports Linux **7.1.x–7.2.x** only.

### Linux 7.2.13+ compatibility patch

[`patches/imac5k-patcher-linux-7.2.13.patch`](../patches/imac5k-patcher-linux-7.2.13.patch) adjusts patch context for 7.2.13+ (applied automatically by `./install.sh 5k`; `.gitmodules` ignores the dirty submodule). Tracked upstream in [PR #18](https://github.com/MarkPronkin/imac5k-universal-linux-patcher/pull/18) — can be dropped once the submodule pin moves past it.

## Install (`./install.sh 5k`)

Needs `base-devel`, `bc`, `pahole`, matching `linux-t2-headers`, ~10 GB free, ~3 min build time on the 8-core iMac Pro (upstream estimates 20–40 min on older 4-core iMacs). Changes made:

1. Replaces `/usr/lib/modules/$(uname -r)/kernel/drivers/gpu/drm/amd/amdgpu/amdgpu.ko.zst` (backup: `amdgpu.ko.zst.stock-backup`).
2. Writes `/etc/limine-entry-tool.d/imac5k-stitch.conf` (`amdgpu.tiled_stitch=1`) and runs `limine-mkinitcpio`.
3. Installs `~/.config/hypr/monitors.lua`.

### Hyprland config (`monitors.lua`)

```lua
-- omarchy_monitor_scale = 2
hl.monitor({ output = "",      mode = "preferred", position = "auto", scale = omarchy_monitor_scale, bitdepth = 10, cm = "dp3" })
hl.monitor({ output = "eDP-1", mode = "preferred", position = "auto", scale = omarchy_monitor_scale, bitdepth = 10, cm = "dp3" })
hl.monitor({ output = "DP-1",  disabled = true })
```

- **`scale = 2`:** Integer 2560×1440 logical workspace (matching macOS; Hyprland rounds 1.5 to 1.6).
- **`bitdepth = 10`:** Required for tile latch on iMac Pro.
- **`cm = "dp3"`:** Prevents sRGB oversaturation on the Display P3 panel.
- **Explicit `eDP-1` rule:** Omarchy's display panel applies saved overrides to `eDP-1` on every reload (including theme changes). Without an explicit `eDP-1` rule to merge into, the panel replaces the catch-all rule and drops back to 8-bit sRGB.
- **`DP-1` disabled:** The right tile is marked non-desktop by the driver; pinning it disabled prevents accidentally enabling it in Omarchy's display panel.

## Verify

```bash
./check.sh
journalctl -k -b 0 | grep 'APPLE5K: link-health'   # expect: PASS: both tiles healthy
hyprctl monitors                                   # expect: 5120x2880, scale 2, XRGB2101010, dp3
```

## After kernel updates

A `linux-t2` update restores stock `amdgpu` (4K). Reboot into the new kernel, then run `./install.sh 5k`. On Linux 7.3+ the patcher refuses cleanly and leaves stock 4K intact.

## Known quirks

- **8-bit hotplug fallback:** If a DRM hotplug drops `eDP-1` to `XRGB8888`, run `hyprctl reload`.
- **Suspend/resume:** Works; tiles re-lock within ~3 s ([sleep.md](sleep.md)).

## Undo

```bash
vendor/imac5k-universal-linux-patcher/scripts/imac-patcher --remove 5k
```

Then revert `omarchy_monitor_scale` to `1.5` and remove `bitdepth = 10` from `monitors.lua`.
