# Sleep & wake

Omarchy's T2 config (`/etc/limine-entry-tool.d/t2-mac.conf`) boots with `intel_iommu=on iommu=pt pm_async=off mem_sleep_default=deep`. Deep S3 suspend works on `linux-t2`, including with the 5K patch (tiles re-lock in ~3 s; Wi-Fi and T2 audio resume cleanly).

## 1. Fix 60 s first-wake Thunderbolt delay (`./install.sh sleep`)

The firmware powers off both Alpine Ridge Thunderbolt 3 controllers (root ports `05:02.0`, `05:03.0`) during deep sleep and does not bring them back (`Unknown header type 7f`, `tb_cfg_read: -108`). USB-C ports stay dead until reboot.

On the first wake of a boot, Linux waits 2×29.7 s for D3cold→D0 on `0000:06:00.0` and `0000:4c:00.0`:

| Resume | Kernel resume time |
|---|---|
| First wake (stock) | ~67 s (59.4 s in TB timeouts) |
| With hook / second wake | ~5.5 s |

`./install.sh sleep` installs `imacpro-tb-sleep.service` ([unit](../config/etc/systemd/system/imacpro-tb-sleep.service), [script](../config/usr/local/bin/imacpro-tb-sleep)): removes both Thunderbolt PCI subtrees before sleep (`sync`, then `echo 1 > .../remove`) and rescans PCI on wake. Unmount any USB-C disks before sleep.

## 2. Fix post-wake CPU 0 load / gmux GPE 13 storm (`./install.sh gmux`)

After resume, ACPI GPE 13 (`\_SB.PCI0.LPCB.GPUC` / `APP000B`, gmux) fires 380–530/s (`/sys/firmware/acpi/interrupts/gpe13`), pinning CPU 0 at ~95% in `kworker/0:*+kacpi_notify` (58–62 °C, fans 1050–1150 rpm). `apple-gmux` only suppresses this `status=0` storm before the first sleep.

The interrupt only signals GPU switching (unused on single-GPU iMac Pro); backlight control via `brightnessctl` uses gmux registers and keeps working with GPE 13 masked.

`./install.sh gmux` adds `acpi_mask_gpe=0x13` ([`/etc/limine-entry-tool.d/imacpro-gmux.conf`](../config/etc/limine-entry-tool.d/imacpro-gmux.conf)), runs `limine-update`, and masks `gpe13` live (drops storm to 0/s, package ~50 °C, fans 800 rpm).

## Notes

- **Do not run `imac-patcher --apply t2suspend`:** Untested on T2; unnecessarily strips hibernation.
- **Hibernate:** Configured by Omarchy (31 GB swapfile + `resume=`), untested here and known to hang on iMac18,3 with the 5K patch.
- **Disabled experiment:** `/etc/limine-darwin.conf.disabled` (`acpi_osi=Darwin`) is not used.

## Undo & verify

```bash
./install.sh sleep-stock   # remove Thunderbolt sleep hook
./install.sh gmux-stock    # remove acpi_mask_gpe=0x13 and unmask gpe13
./check.sh                 # check last wake duration, kernel param, and GPE 13 storm
```
