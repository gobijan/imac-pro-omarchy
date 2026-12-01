# Backgrounds

## Omarchy keeps your own backgrounds per theme

Omarchy finds a user's own backgrounds only in
`~/.config/omarchy/backgrounds/<theme>/`, one folder per theme. The commands
that cycle through, pick and preload backgrounds (`omarchy-theme-set`,
`omarchy-theme-bg-next`, `omarchy-theme-bg-switcher`, `omarchy-theme-bg-cache`,
`omarchy-theme-bg-boot-intro`) all read `backgrounds/$THEME_NAME/` and the
theme's own `backgrounds/`, nothing else. A picture you want with every theme
had to be copied into each folder by hand: 23 stock themes on Omarchy 4.0,
plus every theme you install.

## One shared folder, hard-linked into every theme

`./install.sh backgrounds` sets up `~/.config/omarchy/backgrounds/_shared/`.
Whatever image or video goes in there shows up in every theme, and leaves every
theme when you delete it there.
[`shared-backgrounds-sync`](../config/home/.local/bin/shared-backgrounds-sync)
creates a folder in `backgrounds/` for each theme, stock and user, and
hard-links each shared file into it. Two things run it:

- `shared-backgrounds.path`, a systemd user unit, watches `_shared` and
  `~/.config/omarchy/themes`, so adding, removing or renaming a background,
  or installing a theme, takes effect within about a second.
- `~/.config/omarchy/hooks/theme-set.d/20-shared-backgrounds` runs it after every
  theme change. This covers a stock theme that arrives with an Omarchy update.
  It runs after Omarchy has picked the new theme's first background, so the
  first time such a theme is applied it shows its own background, and the
  shared ones are in its list from then on.

The links take no extra space. When the step first ran here, the folder went
from 22 MB to 11 MB: the same seven images had been copied by hand into two
themes, and the copies became links. A file in a theme folder that has the same
name and content as a shared one is linked the same way. One with the same name
but different content is left alone, and the service log says so.

The script removes only links it made itself. It records each shared file's
inode in `~/.local/state/shared-backgrounds/manifest`. When a file leaves
`_shared`, or is replaced by a different file, only theme files with the
recorded inode are removed. A theme's own backgrounds and files added to a
single theme folder are never touched. If `_shared` itself disappears,
nothing is removed: the links in the themes are then the last copies.

Deleting a shared background from a single theme folder does not stick: the
next run links it in again. To remove it, delete it from `_shared`.

## Why not symlinks

Symlinks break cycling. `omarchy-theme-bg-set` resolves its argument with
`realpath` before it points `~/.local/state/omarchy/current/background` at it.
`omarchy-theme-bg-next` then compares that link's target with the theme's list,
finds no match, because the list has the symlink's path, and starts over at the
first background. In a scratch home with two symlinked backgrounds, running
Omarchy's `omarchy-theme-bg-next` with the shell's IPC stubbed out, five presses
all gave the first one. With hard links, five presses went through both, the
theme's own background, and around again.

A hard link needs the same filesystem as its target. `_shared` sits inside
`backgrounds/`, so that always holds.

## Changes that arrive during a run

A change made while the service was still running started no second run: an
image added and deleted again right away stayed in 22 theme folders, because
the deletion went unnoticed. The script therefore lists `_shared` and the user
themes before and after each pass and runs another pass when the two listings
differ. A file removed while the script is linking it is not an
error; the next pass takes its links back out.

Tested on 2026-11-19: a copied image was in all 24 places (`_shared` and 23
themes) after 750 ms. After deleting it, it was gone from all of them after
750 ms. An image added and deleted again 50 ms later ended with no copy
anywhere, and no run failed.

## Undo

`./install.sh backgrounds-stock` stops the path unit and removes the units, the
hook and the script. The backgrounds already linked into the themes stay where
they are, and so does `_shared`. `./check.sh` reports whether the sync is set
up and whether every shared background is in every theme.
