# Swofty Intro (vmknolle.swofty-intro)

Current version in this repository: **1.2.0** (code = current state, may be newer than the last release).

## Released packages
- (no package in this repository yet - see the addon browser)

## Licence
**All rights reserved** - vmknolle Addon License 1.1 (`LICENSE`): free to download, install and play privately (videos and
streams included) - **only with the official Swofty Launcher** (no other launchers, loaders or clones). Re-uploading, sharing, modifying, reusing the code and any commercial use only with the author's written
permission - ask in the issues of this repository. Versions released before 2026-12-02 stay under the MIT License (their
LICENSE file is kept in `releases/`). Not affiliated with Electronic Arts, Codemasters, Formula One or Swofty.
The Swofty logo, wordmark and name in the intro video belong to Swofty and are used with the permission of Jacob Nardella (Swofty); the vmknolle licence does not apply to them - see `NOTICE_SWOFTY_LOGO.md`.

## Build
No native code: the package is `swofty.json` + the files in `files/` and `assets/`; `tools/` holds the scripts that made the intro video.

---

# Swofty Intro

Replaces the EA SPORTS startup video of F1 25 with a short Swofty logo intro.

- 6 seconds, 1920x1080, 30 fps, Bink 2 (same format as the game's own video)
- Sharp vector Swofty logo, soft glow, light sweep, wordmark
- Soft chimes
- The EA intro subtitle line reads "SWOFTY"

## Install

Install `vmknolle.swofty-intro-1.2.0.swoftyaddon` in the Swofty Launcher and enable it in your profile.
Start the game through Swofty (Play, or `swofty run --apply`). Swofty puts the original video back when you disable the addon or run `swofty restore`.

Use either this addon or EEEE Intro, not both (they replace the same file).

## Changelog

- 1.2.0: spoken "Swofty" (Windows TTS voice) removed, chimes only.
- 1.1.0: logo rendered from the vector icon (was an upscaled 256 px icon), no more glow rings, light sweep, spoken "Swofty".
- 1.0.0: first version.

## Licence

From 2026-12-02: vmknolle Addon License 1.1 (`LICENSE`, all rights reserved) for the author's own parts; versions
released before stay MIT. The Swofty logo, wordmark and name belong to Swofty and are used with the permission of
Jacob Nardella (Swofty) - see `NOTICE_SWOFTY_LOGO.md`; the vmknolle licence does not apply to them.
