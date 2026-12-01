# Power profile, turbo & clock floor

Three independent knobs tuned for lower fan noise and stutter-free Hyprland animations on the 8-core Xeon W-2140B (3.2 GHz base / 4.2 GHz 1-core / 3.9 GHz all-core turbo, 120 W TDP, firmware RAPL long-term limit 200 W).

## 1. Balanced power profile (`./install.sh power`)

Omarchy defaults to `performance` on AC via `omarchy-powerprofiles-init` (`~/.local/state/omarchy/powerprofiles/ac`), setting `intel_pstate` EPP to `performance`. `./install.sh power` runs `omarchy-powerprofiles-set ac balanced` (`balance_performance`), persisted across logins and Omarchy updates.

Idle comparison (alternating 24 s blocks; whole machine = SMC `PSTR`, wall ≈ +10%):

| Metric | `performance` | `balanced` |
|---|---|---|
| Whole machine (SMC `PSTR`) | 129 W | 123 W |
| CPU package (RAPL) | 42 W | 36 W |
| CPU package temp | 56 °C | 54 °C |
| Fans | 850 rpm (bursts 1050) | 800 rpm |

Staying below the 55 °C fan curve threshold ([fans.md](fans.md)) keeps idle fans at 800 rpm.

## 2. Turbo off (`./install.sh cpu`)

Writes `1` to `/sys/devices/system/cpu/intel_pstate/no_turbo` and persists via [`/etc/tmpfiles.d/imacpro-cpu.conf`](../config/etc/tmpfiles.d/imacpro-cpu.conf). Caps CPU at 3.2 GHz base clock (~18% lower all-core / ~24% lower 1-core peak clock).

Full load (`openssl speed -multi 16 -bytes 16384 sha256`):

| Metric | Turbo on | Turbo off |
|---|---|---|
| All-core clock | 3.9 GHz | 3.2 GHz |
| CPU package temp | 84–87 °C | 67–69 °C |
| Fans | 2500 rpm (max) | 1800–1920 rpm |

- `powerprofilesctl` may report `performance` as degraded (`high-operating-temperature`) because `power-profiles-daemon` interprets `no_turbo=1` as thermal throttling; harmless.
- Untested across suspend/resume.

## 3. CPU clock floor (`./install.sh floor`)

With `balanced`, idle cores drop to 1.2 GHz. Opening CPU-rendered 5K windows (e.g. `foot`, 56 MB full-screen buffer uploaded to GPU by Hyprland) misses the 16.7 ms refresh budget from 1.2 GHz and stutters.

`./install.sh floor` writes `76` (76% of 4.2 GHz = 3.2 GHz) to `/sys/devices/system/cpu/intel_pstate/min_perf_pct` and persists via [`/etc/tmpfiles.d/imacpro-cpu-floor.conf`](../config/etc/tmpfiles.d/imacpro-cpu-floor.conf). Idle cores still sleep normally; busy cores run at 3.2 GHz (exact with turbo off).

Measured with `wp_presentation` across 18 `foot` open/close events:

| Floor | Lost frames (18 events) | Idle CPU package (RAPL) | Idle package temp |
|---|---|---|---|
| None (1.2 GHz) | 10, 8 | 22.5 W | 52–53 °C |
| 2.1 GHz (`50`) | 2 | 23.0 W | 52 °C |
| 3.2 GHz (`76`) | 0, 0 | 24.0 W | 54 °C |

- Forcing GPU `power_dpm_force_performance_level=high` also prevents drops, but adds ~30 W idle (46–54 W vs 15–23 W), so GPU clocks are left on `auto`.
- Note: measurements above ran with GPU memory clock stuck at 786 MHz after earlier manual-mode tests (normally 167 MHz idle); re-test post-reboot if occasional drops return.
- Untested across suspend/resume.

## Undo & verify

```bash
./install.sh power-stock   # remove saved AC profile (reverts to performance)
./install.sh cpu-stock     # remove tmpfiles rule, re-enable turbo
./install.sh floor-stock   # remove tmpfiles rule, restore 1.2 GHz idle clock
./check.sh                 # check live and boot-persistent state
```
