<!-- rumdl-disable MD041 -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/halation-dark.svg">
  <img src="docs/halation-light.svg" alt="Halation" width="560">
</picture>

# Run Capture One on Linux

Halation installs the Windows version of Capture One on your Linux desktop and repairs what would otherwise break there. You bring your own licence and the installer from Capture One's website.

**It is early.** Two people have edited and exported with it, on Nobara and on Bazzite. On CachyOS the sign-in page still crashes. [See what works](#what-works) before you give it an evening.

**[Install](#install)** · **[What works](#what-works)** · **[Get help](#get-help)** · **[Contribute](CONTRIBUTING.md)**

<p>
  <img src="docs/photos/kissaten.jpg" alt="An old wooden coffee house behind a small tree, its walls covered in ivy" width="39.7%">
  <img src="docs/photos/pothos.jpg" alt="A single pothos leaf beaded with water drops, lit from the side against black" width="32.4%">
  <img src="docs/photos/goldfish.jpg" alt="A gold fantail goldfish close up, its fins spread, against warm blurred lights" width="25.9%">
</p>

<sub>Photographs by ProtonCats, who makes Halation. All rights reserved.</sub>

## Your exports look the same as on Windows

We exported three RAW files on Windows and again through Halation, on the same computer, and compared every pixel: **0 of 103,629,312 differ.**

<sub>8-bit TIFF, processed on the CPU. Exports processed on the graphics card have not been compared.</sub>

## What works

| Part of Capture One | On Linux today |
|---|---|
| Importing, exporting, catalogs and sessions, adjustments, masks, colour profiles | **Works** |
| Preview while you move a slider | **Slower** than on Windows, 250 to 395 ms behind |
| File dialogs | **Work,** but they are Wine's and not your desktop's |
| True fullscreen | **Can flicker,** seen with adaptive sync on |
| Account window | **Crashes** on Bazzite ([#21](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/21)) |
| Sign-in page | **Crashes** on CachyOS, works on Nobara and Bazzite |

It has run on three computers so far:

| Computer | Capture One | Result |
|---|---|---|
| **Nobara 44,** NVIDIA RTX 3090, Hyprland (XWayland) | 16.9 | Works |
| **Bazzite 44,** Radeon RX 9070 XT, COSMIC (Wayland) | 16.5 | Works, except the account window ([report](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/9)) |
| **CachyOS,** NVIDIA RTX 3090, Hyprland (XWayland) | 16.7 | Installs and starts, then the sign-in page crashes |

Yours isn't listed? [Tell us how it went](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/new?template=test-report.md), also when it failed. That is the most useful thing you can send.

## Install

You need a 64-bit PC with a graphics driver that supports Vulkan, about 12 GB of free space, and the Capture One installer for Windows (the `.exe`).

1. **Install the build tools.** It is one command, and [the install guide has it](docs/install.md#2-install-the-build-tools) for Fedora, Nobara, Arch, CachyOS, Debian and Ubuntu.

2. **Download Halation and run setup** with your installer. It takes about six minutes.

   ```sh
   git clone https://github.com/ProtonCats/Project-Halation-For-Capture-One.git halation
   cd halation
   ./setup ~/Downloads/<the Capture One installer>.exe
   ```

3. **Start Capture One** and sign in as you would on Windows.

   ```sh
   ./run
   ```

New to the terminal? The [install guide](docs/install.md) takes it one step at a time, and shows how to add Capture One to your app menu.

## Your copy stays yours

- **Capture One is never modified.** Halation compares the installed files before and after every start, and reports an error if one has changed. Capture One's own updates are the exception.
- **Your licence is left alone.** Sign-in and activation run as Capture One made them.
- **Halation doesn't track you.** Nothing about you or your pictures is sent to this project. Capture One itself still goes online, as it does on Windows.

The fixes are in Wine, the software that runs Windows programs on Linux. [How it works](docs/how-it-works.md) lists all thirteen.

## Get help

- **Something went wrong:** [Troubleshooting](docs/troubleshooting.md)
- **You have a question:** [Discussions](https://github.com/ProtonCats/Project-Halation-For-Capture-One/discussions/categories/q-a)
- **You found a bug:** [Report it](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/new?template=bug-report.md)
- **You want to fix one, or bring another app:** [Contributing](CONTRIBUTING.md) and the [technical reference](docs/reference.md)

## Legal

Halation is an independent project. It is not affiliated with, endorsed by or sponsored by Capture One A/S, Phase One or Fujifilm. Capture One is a trademark of its owner, used here only to say what Halation runs.

You need your own licensed copy. Halation never downloads, mirrors or links it, and this repository contains no Capture One files or code. It exists so that licensed customers on Linux can run the software they paid for.

Halation's own code is [MIT](LICENSE). The Wine patches are LGPL-2.1-or-later, as Wine is. The Code of Conduct is CC BY 4.0. The photographs are not open source: all rights reserved.
