# Hardware video decode

## Vega UVD 7 capabilities

VA-API via Mesa `radeonsi` (`/usr/lib/dri/radeonsi_drv_video.so`, tested Mesa 26.2.5):
- **Hardware:** H.264, HEVC
- **Software only:** VP9, AV1 (unsupported by UVD 7)

Chromium 155 uses `VaapiVideoDecoder` out of the box (no legacy GL decode flags needed).

## YouTube H.264 extension (`./install.sh video`)

YouTube defaults to AV1/VP9 (CPU decode via `dav1d`). `./install.sh video` installs [`youtube-h264`](../config/home/.local/share/imac-pro-omarchy/chromium/youtube-h264/) to `~/.local/share/imac-pro-omarchy/chromium/youtube-h264` and appends it to `--load-extension` in `~/.config/chromium-flags.conf` (making VP8/VP9/AV1 report unsupported on YouTube + embeds only). Restart Chromium afterwards.

1080p60 embedded YouTube test (10 s, fresh Chromium profile, 0 dropped frames):

| Setup | Decoder | `dav1d` threads | GPU decode engine | Chromium CPU |
|---|---|---|---|---|
| Stock | `Dav1dVideoDecoder` (AV1, SW) | 15 | idle | 105% (1 thread) |
| Extension | `VaapiVideoDecoder` (H.264, HW) | 0 | 82% busy | 28% (1 thread) |

- **Trade-off:** YouTube H.264 caps at 1080p SDR. Other sites are unaffected.
- **After `omarchy-refresh-chromium`:** Flags file resets; `./check.sh` warns and `./install.sh video` restores it.
- **Verify:** DevTools → More tools → Media → `kVideoDecoderName` (`VaapiVideoDecoder`).
- **Undo:** `./install.sh video-stock`.
