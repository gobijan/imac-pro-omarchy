# Shared backgrounds

Omarchy only reads per-theme directories (`~/.config/omarchy/backgrounds/<theme>/`). `./install.sh backgrounds` sets up a single shared directory (`~/.config/omarchy/backgrounds/_shared/`) whose images/videos are hard-linked into every stock and user theme.

## How it works

[`shared-backgrounds-sync`](../config/home/.local/bin/shared-backgrounds-sync) mirrors `_shared/` into every theme folder under `backgrounds/` using hard links (zero extra disk space) and tracks managed inodes in `~/.local/state/shared-backgrounds/manifest`.

Triggered by:
- `shared-backgrounds.path` (systemd user unit watching `_shared/` and `~/.config/omarchy/themes/`).
- `~/.config/omarchy/hooks/theme-set.d/20-shared-backgrounds` (picks up new stock themes after Omarchy updates).

Rules & safety:
- **Hard links, not symlinks:** `omarchy-theme-bg-set` resolves paths with `realpath`, which breaks `omarchy-theme-bg-next` cycling when given symlinks. Because `_shared/` lives inside `backgrounds/`, hard links stay on the same filesystem.
- **Non-destructive cleanup:** Only files matching a recorded manifest inode are removed when deleted from `_shared/`. Theme-specific files and name collisions with different content are never touched (collisions are logged). If `_shared/` itself disappears, nothing is deleted.
- **Delete from `_shared/`:** Removing a hard link from a single theme folder does not stick; the next sync recreates it.
- **Race handling:** The script re-checks `_shared/` and theme listings after each pass and loops if anything changed mid-run.

## Install & undo

```bash
./install.sh backgrounds         # install script, systemd path unit, and theme-set hook
./install.sh backgrounds-stock   # remove automation (keeps _shared/ and existing links)
./check.sh                       # verify sync unit and link coverage
```
