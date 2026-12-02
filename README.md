# iMac Pro (2017) on Omarchy

Configs, scripts, and patches for running [Omarchy](https://omarchy.org) (Arch Linux + Hyprland) on the **iMac Pro (`iMacPro1,1`)**. Fixes native 5K, 4-speaker crossover/EQ, sleep/wake, quiet fans, hardware video decode, and Wi-Fi firmware backup.

Tested on iMac Pro (Xeon W-2140B, Radeon Pro Vega 64, 32 GB RAM) with Omarchy, Limine, Hyprland 0.56.2, `linux-t2` 7.2.11+, and Mesa 26.2.5.

## Status

| Feature | Status | Details |
|---|---|---|
| Native 5K (5120×2880 @ 60 Hz, 10-bit, Display P3) | ✅ | Patched `amdgpu` (`./install.sh 5k`), [docs/display-5k.md](docs/display-5k.md) |
| Speakers (2 woofers + 2 tweeters) | ✅ | PipeWire crossover + Apple EQ (`./install.sh audio`), [docs/audio.md](docs/audio.md) |
| GPU video decode | ✅ | H.264/HEVC via VA-API + YouTube H.264 extension (`./install.sh video`), [docs/video.md](docs/video.md) |
| Headphone jack | ✅ | Works; no jack detection (select manually) |
| Wi-Fi (BCM4364) | ✅ | Needs private Apple firmware backup (`./install.sh firmware`), [docs/wifi-bluetooth.md](docs/wifi-bluetooth.md) |
| Bluetooth | ✅ | Works out of the box |
| FaceTime HD camera & ambient light sensor | ✅ | T2 USB power rule (`./install.sh udev`) |
| Suspend (deep S3) | ✅ | Thunderbolt sleep hook avoids 60 s first-wake delay (`./install.sh sleep`); USB-C dead after wake, [docs/sleep.md](docs/sleep.md) |
| Post-wake CPU 0 load | ✅ | Masks gmux GPE 13 storm (`./install.sh gmux`), [docs/sleep.md](docs/sleep.md) |
| Hibernate | ❔ | Configured by Omarchy, untested |
| Fan control | ✅ | Patched `t2fanrd`: 800 rpm idle, GPU temp tracking (`./install.sh fans`), [docs/fans.md](docs/fans.md) |
| Power profile | ✅ | `balanced` on AC (`./install.sh power`), [docs/power.md](docs/power.md) |
| Turbo off | ✅ | Caps CPU at 3.2 GHz base clock: 68 °C / 1900 rpm under load (`./install.sh cpu`), [docs/power.md](docs/power.md) |
| CPU clock floor | ✅ | 3.2 GHz floor for busy cores; eliminates Hyprland open-window stutter (`./install.sh floor`), [docs/power.md](docs/power.md) |
| Shared backgrounds | ✅ | Hard-links `~/.config/omarchy/backgrounds/_shared` into all themes (`./install.sh backgrounds`), [docs/backgrounds.md](docs/backgrounds.md) |
| Keychron K3 lighting | ✅ | Per-key RGB from `keyboard/layout.toml` + udev rule (`./install.sh keyboard`), [docs/keyboard.md](docs/keyboard.md) |

## Handled by Omarchy

Omarchy's T2 installer (`install/hardware/apple/fix-t2.sh` + hardware hooks) already handles:

- `linux-t2` (+ headers), `apple-t2-audio-config`, `apple-bcm-firmware-fetcher`, `t2fanrd`
- T2 keyboard modules in initramfs and `hid_apple fnmode=2`
- Kernel flags: `intel_iommu=on iommu=pt pm_async=off mem_sleep_default=deep`
- `brcmfmac` WPA-handshake fix (`feature_disable=0x82000`)

## Wi-Fi firmware

Apple's Broadcom firmware cannot be redistributed and **cannot** be downloaded via macOS Recovery on `iMacPro1,1` ([details](docs/wifi-bluetooth.md)). Back up `/lib/firmware/brcm` before wiping macOS:

```bash
# Private GitHub repo (restored by `./install.sh firmware`)
./backup-firmware.sh private-repo <your-user>/imac-pro-omarchy-firmware

# Or offline archive
./backup-firmware.sh backup
./backup-firmware.sh restore <archive>
```

Point `./install.sh firmware` (or `all`) at your own repo with `FIRMWARE_REPO=<your-user>/<repo>`.

## Fresh install

1. Install Omarchy (use Ethernet or USB tethering until Wi-Fi firmware is restored).
2. Clone with submodule:

   ```bash
   git clone --recursive https://github.com/gobijan/imac-pro-omarchy ~/Work/imac-pro-omarchy
   cd ~/Work/imac-pro-omarchy
   ```

3. Run the installer (~3 min for the 5K module build on the 8-core Xeon), then reboot:

   ```bash
   ./install.sh all   # or FIRMWARE_REPO=<user>/<repo> ./install.sh all
   ```

   Individual steps: `firmware`, `audio`, `udev`, `fans`, `sleep`, `gmux`, `video`, `power`, `cpu`, `floor`, `backgrounds`, `keyboard` *(not in `all`)*, `display`, `5k`.
   Revert targets: `<step>-stock` for `fans`, `sleep`, `gmux`, `video`, `power`, `cpu`, `floor`, `backgrounds`, `keyboard`.

4. Verify:

   ```bash
   ./check.sh
   ```

## After updates

- **Kernel (`linux-t2`) update:** Restores stock `amdgpu` (4K). Reboot into the new kernel, then run `./install.sh 5k`. Supports Linux 7.1.x–7.2.x; 7.3+ refuses cleanly and stays on stock 4K.
- **`omarchy-refresh-chromium`:** Resets `~/.config/chromium-flags.conf` (drops YouTube H.264). Re-run `./install.sh video`.
- **`alsa-ucm-conf` update:** Re-run `./install.sh audio` to refresh UCM symlinks.
- **Everything else** (`udev`, `fans`, `sleep`, `gmux`, `power`, `cpu`, `floor`, `backgrounds`, `keyboard`) survives pacman and Omarchy updates.

## Layout

```text
install.sh              Installer with per-feature and *-stock revert targets (backs up replaced files)
check.sh                Read-only health check for all features
backup-firmware.sh      Backup/restore Broadcom firmware (private GitHub repo or .tar.zst)
measure-speakers.py     Speaker sweep measurement using built-in mics (requires uv)
config/home/            Files installed to ~ (Hyprland, PipeWire, UCM, systemd user, Chromium ext, background sync)
config/etc/             Files installed to /etc (udev, systemd, t2fand-quiet, Limine, tmpfiles)
config/usr/local/       Thunderbolt sleep hook script
patches/                t2fanrd-quiet.patch, imac5k-patcher-linux-7.2.13.patch
keyboard/               k3light.py, layout.toml, and K3 shortcut notes
docs/                   Per-topic technical notes
vendor/                 Pinned imac5k-universal-linux-patcher submodule
```

## Credits

- [MarkPronkin/imac5k-universal-linux-patcher](https://github.com/MarkPronkin/imac5k-universal-linux-patcher) (native 5K stack from [drm/amd#4455](https://gitlab.freedesktop.org/drm/amd/-/issues/4455), nicktau's iMac Pro patches, ahmadtv's `omarchy-imac18-3-patch`)
- [MrHogun/imac-a2115-linux](https://github.com/MrHogun/imac-a2115-linux) (Apple speaker EQ coefficients)
- [t2linux](https://wiki.t2linux.org) (T2 kernel, drivers, docs)
- [Omarchy](https://omarchy.org)

## Disclaimer & License

The 5K step replaces `amdgpu.ko.zst` with an alpha-stage patched build (stock module is backed up; restore with `vendor/imac5k-universal-linux-patcher/scripts/imac-patcher --remove 5k`).

MIT for this repo's own files. See [LICENSE](LICENSE) and [THIRD_PARTY.md](THIRD_PARTY.md).
