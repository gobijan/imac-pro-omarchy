# Wi-Fi & Bluetooth

## Back up Broadcom firmware before wiping macOS

Chip: Broadcom BCM4364 rev 3 (Apple module `"ekans"`). Firmware is proprietary, not in `linux-firmware`, and **cannot** be extracted from Apple's Recovery image on `iMacPro1,1` ([t2linux Wi-Fi guide](https://wiki.t2linux.org/guides/wifi-bluetooth/)). Once macOS is wiped, `/lib/firmware/brcm` (240 files, ~25 MB; iMac Pro uses `brcmfmac4364b2-pcie.apple,ekans.*`) is your only copy.

```bash
# Option A: Private GitHub repo (script refuses if repo isn't PRIVATE)
./backup-firmware.sh private-repo <your-user>/imac-pro-omarchy-firmware
FIRMWARE_REPO=<your-user>/imac-pro-omarchy-firmware ./install.sh firmware

# Option B: Offline archive (~7 MB)
./backup-firmware.sh backup
./backup-firmware.sh restore /path/to/apple-brcm-firmware-<date>.tar.zst
```

Both methods preserve the NVRAM symlink below.

## NVRAM symlink

If Wi-Fi fails with `brcmf_pcie_download_fw_nvram: FW failed to initialize`, ensure this symlink exists:

```bash
cd /lib/firmware/brcm
sudo ln -s 'brcmfmac4364b2-pcie.apple,ekans-HRPN-u-7.5.txt' 'brcmfmac4364b2-pcie.apple,ekans.txt'
```

## Notes

- **WPA handshake (already fixed by Omarchy):** `/etc/modprobe.d/brcmfmac.conf` sets `options brcmfmac feature_disable=0x82000`.
- **Harmless log noise:** `brcmf_p2p_set_firmware ... ret -52` (Wi-Fi Direct only) and Bluetooth `firmware Patch file not found ... 'brcm/BCM.hcd'` (works fine on ROM firmware).

## Verify

```bash
journalctl -k -b 0 | grep 'Firmware: BCM4364'
bluetoothctl show | grep Powered
```
