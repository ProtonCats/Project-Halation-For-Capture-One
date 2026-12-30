# Troubleshooting

## Setup or run stopped with a message

Look for the words your terminal printed.

- **`missing required tools: ...`**: install the tools it names ([step 2](install.md#2-install-the-build-tools)), then run setup again.
- **`missing development packages (pkg-config names): ...`**: install the development packages for your distribution ([step 2](install.md#2-install-the-build-tools)), then run setup again.
- **`/lib/ld-linux.so.2: could not open`** in `pfx/.setup.log`, after `prefix: failed`: the 32-bit C library is missing. On Fedora, `sudo dnf install glibc.i686`, delete the unfinished `pfx` folder and run setup again.
- **`no driver could be loaded`** in `pfx/.setup.log`, with `installer failed`: the 32-bit libraries are missing. On Fedora, `sudo dnf install libX11.i686 libXext.i686 freetype.i686 vulkan-loader.i686`, delete the unfinished `pfx` folder and run setup again from a desktop session.
- **`... remove <folder> before retrying`**: a folder no longer matches what setup built in it. Delete that folder, then run setup again. Never delete a finished prefix (`pfx`) for this.
- **`... was left as it is: ...`**: keep the folder. The text after the colon is the reason, for example that the app is open or an update is not finished. If the app no longer starts, open an issue before removing anything.
- **`a local installer file is required`**: the path after `./setup` must point to the installer `.exe`.
- **"Open With plugin could not be enabled"** in Capture One: that plugin needs Microsoft's .NET Framework 4.8; see the [reference](reference.md#optional-the-plugin-runtime). Click Cancel to go on without it.

## Small windows open fullscreen, or the monitor goes black

Some desktops, mostly Hyprland setups, have a rule that treats every window of the class `steam_app_...` as a game. Capture One's windows have the class `steam_app_captureone`. Leave that class out of the rule. On Hyprland, `hyprctl clients` shows the class of each open window.

## The account window crashes

The account window crashes on Bazzite. There is no fix yet. If you see it too, add your distribution, graphics card and the last lines from the terminal to [#21](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/21).

## Something else

[Ask in Discussions](https://github.com/ProtonCats/Project-Halation-For-Capture-One/discussions/categories/q-a), or [report a bug](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/new?template=bug-report.md) with the output of `./setup` or `./run`. Remove user names, home paths, serial numbers and account details first.
