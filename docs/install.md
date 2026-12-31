# Install Halation

Every step from a fresh Linux desktop to Capture One in your app menu. Used to building from source? The [short version](../README.md#install) is enough.

## 1. Check your computer

- **Linux on a 64-bit PC** (x86-64), with a graphics driver that supports Vulkan. NVIDIA and AMD cards have been used so far; Intel has not.
- **About 12 GB of free space** in your home folder.
- **The Capture One installer for Windows** (the `.exe` file) from the official Capture One website, and your Capture One account.

## 2. Install the build tools

Setup runs Windows steps inside `umu-run` (Steam Linux Runtime 3.0 / sniper), so host 32-bit Wine libraries are no longer required for setup. When a prebuilt overlay is pinned for the current release, `./setup` only needs `umu-run` and `python3` (plus `git` to clone the repo). Until an overlay is pinned—or when you pass `./setup --build-from-source`—setup compiles the Wine patches locally and needs the build tools below.

Open a terminal and run the command for your distribution.

**Fedora and Nobara:**

```sh
sudo dnf install git-core curl autoconf perl-interpreter bison flex make gcc clang lld llvm binutils patch \
  pkgconf-pkg-config python3 libX11-devel libXi-devel libXext-devel libXrandr-devel libXrender-devel \
  libXfixes-devel libXcursor-devel libXcomposite-devel libXinerama-devel vulkan-loader-devel wayland-devel \
  libxkbcommon-devel ocl-icd-devel freetype-devel fontconfig-devel dbus-devel libglvnd-devel glibc-devel
```

Nobara already includes `umu-launcher`. On Fedora, install the `.rpm` for your release from the [umu-launcher releases](https://github.com/Open-Wine-Components/umu-launcher/releases).

**Debian 13 and Ubuntu 24.04**:

```sh
sudo dpkg --add-architecture i386 && sudo apt update
sudo apt install git curl autoconf perl bison flex make gcc clang lld llvm binutils patch pkg-config python3 \
  libx11-dev libxi-dev libxext-dev libxrandr-dev libxrender-dev libxfixes-dev libxcursor-dev libxcomposite-dev \
  libxinerama-dev libvulkan-dev libwayland-dev libxkbcommon-dev libxkbregistry-dev ocl-icd-opencl-dev \
  libfreetype-dev libfontconfig-dev libdbus-1-dev libegl-dev libc6-dev
```

The first line switches on 32-bit packages, which `umu-launcher` depends on.

Then install `umu-launcher` from the `.deb` packages on its [releases page](https://github.com/Open-Wine-Components/umu-launcher/releases).

**Arch and CachyOS:** `umu-launcher` is in the `multilib` repository. CachyOS has it on; on plain Arch the first line switches it on.

```sh
sudo sed -i '/^#\[multilib\]/,/^#Include/s/^#//' /etc/pacman.conf && sudo pacman -Syu
sudo pacman -S --needed git curl autoconf perl bison flex make gcc clang lld llvm binutils patch pkgconf python \
  umu-launcher libx11 libxi libxext libxrandr libxrender libxfixes libxcursor libxcomposite libxinerama \
  vulkan-icd-loader vulkan-headers wayland libxkbcommon ocl-icd opencl-headers freetype2 fontconfig dbus libglvnd
```

**openSUSE Tumbleweed:**

```sh
sudo zypper install git-core curl autoconf perl bison flex make gcc clang lld llvm binutils patch pkg-config python3 \
  libX11-devel libXi-devel libXext-devel libXrandr-devel libXrender-devel libXfixes-devel libXcursor-devel \
  libXcomposite-devel libXinerama-devel vulkan-devel wayland-devel libxkbcommon-devel libxkbregistry-devel \
  ocl-icd-devel freetype2-devel fontconfig-devel dbus-1-devel libglvnd-devel glibc-devel
```

openSUSE does not package `umu-launcher`. Install the `zipapp` file from its [releases page](https://github.com/Open-Wine-Components/umu-launcher/releases):

```sh
curl -LO https://github.com/Open-Wine-Components/umu-launcher/releases/download/1.4.4/umu-launcher-1.4.4-zipapp.tar
tar -xf umu-launcher-1.4.4-zipapp.tar
sudo install -m 755 umu/umu-run /usr/local/bin/umu-run
```

**Bazzite** can't install these directly. One person got there [with a Fedora 43 distrobox](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/9). Use the Fedora command above inside it. That report also installed `wine` and `wine32`; setup on a plain Fedora 43 does not need them ([#20](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/20)).

**For fast image processing,** install your graphics driver's OpenCL support too. It is often a separate package. Without it, Capture One processes images on the CPU.

## 3. Download Halation

```sh
git clone https://github.com/ProtonCats/Project-Halation-For-Capture-One.git halation
cd halation
```

## 4. Run setup

Give it the path to the installer you downloaded:

```sh
./setup ~/Downloads/<the Capture One installer>.exe
```

It takes about six minutes and prints a line for each finished step. These are the times from one computer:

```console
fetch: complete (38.5s)
build: complete (59.0s)
assemble: complete (0.3s)
build-unix: complete (68.9s)
assemble-unix: complete (0.4s)
switch: complete (0.2s)
prefix: complete (164.6s)
```

`prefix: complete` means it is done. The Capture One installer needs no clicks. An empty window called "Setup" may appear while it works; leave it open, it closes by itself. You can run setup again at any time: finished steps are checked and skipped.

## 5. Start Capture One

```sh
./run
```

Sign in as you would on Windows. In Capture One's file dialogs your Linux files are on drive `Z:`, so your home folder is `Z:\home\<your user name>`.

## 6. Add it to your app menu

Save this as `~/.local/share/applications/halation.desktop`, with the real path to your `halation` folder:

```ini
[Desktop Entry]
Type=Application
Name=Capture One (Halation)
Exec=/home/<your user name>/halation/run %F
Icon=camera-photo
Categories=Graphics;Photography;
StartupWMClass=steam_app_captureone
MimeType=application/x-captureone-catalog;application/x-captureone-session;
```

### Open catalogs and sessions from your file manager

A catalog is the `.cocatalogdb` file in its folder, a session the `.cosessiondb` file. To have a double-click open them, tell your desktop what they are. Save this as `~/.local/share/mime/packages/halation.xml`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/x-captureone-catalog">
    <comment>Capture One catalog</comment>
    <glob pattern="*.cocatalogdb"/>
  </mime-type>
  <mime-type type="application/x-captureone-session">
    <comment>Capture One session</comment>
    <glob pattern="*.cosessiondb"/>
  </mime-type>
</mime-info>
```

Then run:

```sh
update-mime-database ~/.local/share/mime
xdg-mime default halation.desktop application/x-captureone-catalog application/x-captureone-session
```

From a terminal, `./run "<the file>"` does the same, also while Capture One is open.

## Text and buttons too small?

On a high-resolution screen, start with the size your desktop uses, for example 150 %. Close Capture One first:

```sh
./run --scale 150
```

Halation keeps the setting, so later starts need no option. `./run --scale 100` puts it back.

## Update

```sh
cd halation
git pull
./setup ~/Downloads/<the Capture One installer>.exe
```

Setup checks every finished step. When an update of Halation changes a patch or the GE-Proton release, setup builds the new runner beside the one you have and switches over at the end; close Capture One for that. If the build fails, the old runner stays in use.

**When Halation's profile changes**, close Capture One first. Setup applies the difference to the prefix you have: the installer does not run again and the app's files are not touched. The same happens after a new GE-Proton release, whose first start sets some of the settings anew.

**When Capture One updates itself**, let the update finish and close the app, then run `./setup`. It recognises an update by the program's higher version and records the new files. This has been tested with stand-in programs and with a Capture One 16.7.2 to 16.9.3 update ([CachyOS notes](cachyos.md)).

**Keep `pfx`.** It holds your installed Capture One, its settings and its activation. Setup never names a finished prefix for removal. When it cannot accept one, it leaves it as it is and says why.

## Remove

Everything Halation made is in `~/.local/share/halation-layer`, plus the `halation` folder you cloned; delete both to remove it. If you added the desktop entry and file associations in step 6, also remove `~/.local/share/applications/halation.desktop` and `~/.local/share/mime/packages/halation.xml` and run `update-mime-database ~/.local/share/mime`. Catalogs and sessions you saved inside the prefix (under `pfx/drive_c/users/steamuser`) go with it, so copy them out first.

Something didn't work? See [Troubleshooting](troubleshooting.md).
