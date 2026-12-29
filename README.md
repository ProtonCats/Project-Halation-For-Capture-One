<!-- rumdl-disable MD041 -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/halation-dark.svg">
  <img src="docs/halation-light.svg" alt="Halation" width="560">
</picture>

# Capture One on Linux

Halation installs the Windows version of Capture One on a Linux desktop and patches Wine where the application would otherwise fail. It requires your own Capture One licence and the installer from the Capture One website.

The project is at an early stage and has had little testing outside the maintainer's computer.

[Installation](#installation) · [Status](#status) · [Support](#support) · [Contributing](CONTRIBUTING.md)

## Installation

Requirements:

- a 64-bit x86 computer with a graphics driver that supports Vulkan
- about 12 GB of free disk space
- the Capture One installer for Windows (`.exe`)

First install the build dependencies for your distribution, as listed in the [installation guide](docs/install.md#2-install-the-build-tools). Then run:

```sh
git clone https://github.com/ProtonCats/Project-Halation-For-Capture-One.git halation
cd halation
./setup ~/Downloads/<the Capture One installer>.exe
./run
```

Setup takes several minutes. The guide also explains how to update, remove and add an application menu entry.

## Status

Signing in, importing, exporting, catalogs, sessions, adjustments, masks and colour profiles work.

Known limitations:

- The preview lags 250 to 395 ms behind a slider, which is slower than on Windows.
- File dialogs are Wine's, not those of your desktop.
- True fullscreen can flicker; this has been observed with adaptive sync enabled.
- On Bazzite, opening the account window crashes the application ([#21](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/21)).

Tested configurations:

| System | Graphics and desktop | Capture One | Notes |
|---|---|---|---|
| Nobara 44 | NVIDIA RTX 3090, Hyprland (XWayland) | 16.9 | |
| Bazzite 44 | Radeon RX 9070 XT, COSMIC (Wayland) | 16.5 | Account window crashes ([report](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/9)) |
| CachyOS | NVIDIA RTX 3090, Hyprland (XWayland) | 16.9 | Brief test only |

Reports from other systems are welcome, including failed attempts. Please use the [test report form](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/new?template=test-report.md).

## What Halation changes

The fixes are made in Wine, the compatibility layer that runs Windows programs on Linux; [How it works](docs/how-it-works.md) describes each patch. Capture One's installed files are not modified. Halation compares them before and after every launch and reports any change, except after Capture One updates itself. Sign-in and activation are not altered. Halation sends no data to this project, although Capture One connects to the network as it does on Windows.

## Support

- [Troubleshooting](docs/troubleshooting.md)
- [Questions](https://github.com/ProtonCats/Project-Halation-For-Capture-One/discussions/categories/q-a)
- [Bug reports](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/new?template=bug-report.md)
- [Contributing](CONTRIBUTING.md) and the [technical reference](docs/reference.md)

## Legal

Halation is an independent project. It is not affiliated with, endorsed by or sponsored by Capture One A/S, Phase One or Fujifilm. Capture One is a trademark of its owner, used here only to say what Halation runs.

You need your own licensed copy. Halation never downloads, mirrors or links it, and this repository contains no Capture One files or code. It exists so that licensed customers on Linux can run the software they paid for.

Halation's own code is [MIT](LICENSE). The Wine patches are LGPL-2.1-or-later, as Wine is. The Code of Conduct is CC BY 4.0.
