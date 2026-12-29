<!-- SPDX-FileCopyrightText: 2026 ProtonCats and contributors -->
<!-- SPDX-License-Identifier: MIT -->

# Profile settings

Each setting in `profile.json` and what it fixes.

- Install folder: `drive_c/Program Files/Capture One` identifies the protected install tree.
- `app_id`: gives the windows the class `steam_app_captureone`. Under `steam_app_default`, which umu gives every program without an ID, a desktop's rules for games caught Preferences and other small windows and made them fullscreen.
- Installer switches: `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-` select the public silent installation mode; `/LOG=C:\halation-install.log` keeps the installer's own log inside the prefix (`drive_c/halation-install.log`), since the installer sometimes stops in its preparing stage.
- Prerequisites: none; the installer supplies its own runtimes.
- Windows version: `win10` selects the measured base configuration.
- `wintab32=disabled`: avoids a fatal X error during the tablet scan.
- `Avalon.Graphics\DisableHWAcceleration=1`: forces software WPF rendering because GPU rendering is black or white.
- `msedgewebview2.exe\Version=win8`: avoids the missing GPU swap chain in the web view helper.
- `Fonts\Replacements`, `Segoe UI` and `Segoe UI Semibold` to `Tahoma`: GE-Proton's own default maps both to Times New Roman, so interface text came out in a serif. `Georgia` to `Times New Roman`: DirectWrite does not list the runner's Georgia file, which has the same shapes.
- `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--disable-gpu`: disables GPU use in the web view at launch.
