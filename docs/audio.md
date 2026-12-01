# Audio (4-speaker crossover & EQ)

## Hardware

`t2bce_audio` exposes `Apple T2 Audio` with no hardware crossover (a plain stereo upmix sends bass to the tweeters):

| PCM | Device | Channels |
|---|---|---|
| 0 | Speakers: 0/1 = L/R woofers, 2/3 = L/R tweeters | 4 out |
| 1 | Microphone array | 4 in |
| 100 | Headphone jack codec | 2 out / 1 in |

## Setup (`./install.sh audio`)

1. **UCM override** (`config/home/.config/alsa-ucm2/conf.d/AppleT2x4/`): Replaces `apple-t2-audio-config`'s `AppleT2x4` profile to expose PCM 0 as a raw 4-channel sink (*Speaker drivers (raw, no crossover)*), plus mic array and headphone jack. Activated via `ALSA_CONFIG_UCM2` in systemd user drop-ins (`t2-ucm.conf`).
   - Because `ALSA_CONFIG_UCM2` replaces the full UCM tree, `./install.sh audio` mirrors `/usr/share/alsa/ucm2` via symlinks into `~/.config/alsa-ucm2` (pruning stale links). Re-run after `alsa-ucm-conf` updates.

2. **PipeWire filter chain** (`config/home/.config/pipewire/imacpro-speakers.conf`): Creates the default stereo sink `imacpro_speakers` (*iMac Pro Speakers*), running in a dedicated user service (`imacpro-speakers.service`) so restarts don't disturb other apps' audio streams:

   ```text
   stereo in
     -> 12-band input EQ -> -5 dB pre-split gain
     -> tweeters (RL/RR): -2.5 dB, 2× high-pass ~3.0 kHz, EQ
     -> woofers  (FL/FR): 3× low-pass ~1.39 kHz, EQ
   ```

   - Apply config edits with `systemctl --user restart imacpro-speakers`. If the service stops, audio falls back to the raw uncrossed sink.
   - Base coefficients come from macOS iMac19,1 tuning via [MrHogun/imac-a2115-linux](https://github.com/MrHogun/imac-a2115-linux) (MIT), channel-remapped (iMac Pro has woofers on FL/FR; iMac19,1 has tweeters). Apple's dynamic compressor/limiter is omitted.
   - PipeWire caps biquad Q at 10, so eight post-crossover notches (`twl_5`/`twr_5` @ 1.18 kHz; `wol_7`/`9`/`10` & `wor_*` @ 1.9/2.5/3.0 kHz; Apple Q 11.3–16.5) run at Q 10.

### iMac Pro tuning overrides

Four bands differ from the iMac19,1 baseline (first three tuned by ear; `wol_6`/`wor_6` from in-box sweep measurement to flatten a 85–170 Hz woofer hump):

| Node | Band | Apple (iMac19,1) | This repo |
|---|---|---|---|
| `inl_5`, `inr_5` | Input EQ 320 Hz | −4.27 dB | −8.00 dB |
| `inl_2`, `inr_2` | Input EQ 4.4 kHz | +1.59 dB | +4.00 dB |
| `gtwl`, `gtwr` | Tweeter gain | 0.746917 | 0.940309 (+2 dB) |
| `wol_6`, `wor_6` | Woofer EQ | 425 Hz, Q 4.70, +4.39 dB | 130 Hz, Q 1.40, −7.00 dB |

### Measurements & live tuning

- `./measure-speakers.py` (needs `uv`) runs −20 dBFS log sweeps at 100% volume (restored afterwards; keep quiet during run) recorded via the 4 built-in mics (reliable 50–180 Hz, <4 dB mic spread).
- In a 30 ms anechoic window against the 300–1000 Hz mean, the 135 Hz hump dropped by ~6 dB (12.7 dB → 6.5 dB above mids).
- Live parameter tweaks (lost on service restart):

  ```bash
  pw-cli e imacpro_speakers Props
  pw-cli s imacpro_speakers Props '{ params = [ "gtwl:Mult" 0.838 "gtwr:Mult" 0.838 ] }'
  ```

## Notes

- **Headphones:** No jack detection; select *Apple Audio Device Headphones* manually.
- **Do not run `imac-patcher --apply t2speakers`:** It uses a plain upmix with no crossover and targets `pro-output`.
