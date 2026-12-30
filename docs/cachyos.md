<!-- SPDX-FileCopyrightText: 2026 ProtonCats and contributors -->
<!-- SPDX-License-Identifier: MIT -->

# CachyOS test report

First run of Halation off Fedora-based systems, 2026-12-28. It records that day and the next; the install guide is what is current.

**Machine.** CachyOS, NVIDIA RTX 3090 (driver 620.85.02), Hyprland through XWayland with `force_zero_scaling`, GE-Proton 11-12, Capture One 16.7.2 (16.9 is the version tested on Nobara).

## Build

The README's Arch command names every package needed. On this machine only two were missing:

```sh
sudo pacman -S --needed vulkan-headers opencl-headers
```

Without them `./setup` stops before any work with `missing development packages (pkg-config names): OpenCL`. The `OpenCL.pc` of `ocl-icd` requires the one from `opencl-headers`.

With them, `./setup` completed every step: fetch 11.6 s, build 56.2 s, assemble 0.3 s, build-unix 66.1 s, assemble-unix 0.6 s, switch 0.2 s, prefix 146.1 s. The tests (337) passed.

## Run

`./run` starts `CaptureOne.exe`, and the welcome window is drawn whole, at 900x620 on a screen without scaling. Closing it ends the run with exit 0 and an unchanged install folder.

**With 16.9.3** (the app updated itself from 16.7.2 on 2026-12-29, still signed in after it): seven RAF files from an X-T2 and an X-T5 imported; Auto Adjust changed the picture and Undo gave it back to the pixel; all seven exported as 8-bit TIFF in 1.6 s, each matching the camera's own preview (correlation 0.980 to 0.999). During the export `nvidia-smi pmon` showed `CaptureOne.exe` at up to 23 % of the RTX 3090 and its memory rising from 1.5 to 3.8 GB.

The account window ("My Capture One") opened 10 of 10 times on the RTX 3090, and 5 times without a crash on the built-in Radeon (Mesa 26.3.3), both on an invisible X display.

Not yet checked: masks, a long editing session.

## The sign-in page did not crash (corrected)

**Seen.** On 2026-12-29 at 01:14, after "Let's get started", the sign-in page (WebView2) left three crash dumps within a minute. They were first read as crashes.

**What they are.** All three carry the exception code `0x0517A7ED`. Crashpad, the crash reporter in WebView2, uses it for a report written while the program keeps running (`kSimulatedExceptionCode` in its `crashpad_client_win.cc`). Why WebView2 wrote them is not known.

**The sign-in worked.** Capture One's log has "Interactive token request has been success" at 01:14:24 and a validated token one second later. The app was closed in the ordinary way at 01:14:52.

**Again on 2026-12-29, 06:50,** with the same three kinds of report: signed in, activated at 06:51:03, main window open.

**Where to look.** The dumps are in the prefix under `AppData/Local/CaptureOne/CaptureOneOneClickActivationViewUserDataFolder/EBWebView/Crashpad/reports`, the app's log is `AppData/Local/CaptureOne/Logs/Application.log`. Both can hold account data: never commit or post them.

## The graphics card was not found (fixed in `run`)

**Seen.** `repro/p2-opencl-list`, started the way `./run` starts the app, found no OpenCL platform (`clGetPlatformIDs` -1001). Capture One would have processed images on the CPU.

**Cause.** `./run` named the folder with the driver list without a slash at its end. `ocl-icd`, the OpenCL loader of Arch-based systems, finds nothing in a folder named like that.

**Now.** The same program finds NVIDIA CUDA with the GeForce RTX 3090. Capture One uses the card too, see Run.

## Updating

A second `./setup` on 2026-12-29 rebuilt the runner beside the one in use and switched over. The prefix was verified and left alone.

## Oversized splash screen (fixed in the desktop's rules)

**Seen.** The splash screen filled the whole monitor, and the monitor itself misbehaved.

**Cause.** Capture One runs with the window class `steam_app_default` (`GAMEID=umu-default`). The Hyprland game rules on this system make any titled window of such a class fullscreen, size it to the monitor and mark it `content = "game"`. The splash, titled `Welcome to Capture One`, opened at 2560x1440 instead of 600x413. The same desktop turns on adaptive sync and direct scanout for game content (`vrr = 3`, `direct_scanout = 2`), which is the likely reason the monitor misbehaved; that part was not measured.

**Not only the splash.** "Preferences", "Software Update" and "Resource Hub" have no "Capture One" in their title, so excluding that title was not enough: they matched the same rule, and the main monitor went black.

**Fix.** Since #78 Capture One has the class `steam_app_captureone`. Leave it out of the game rule, and let its windows float at their own size, all but the main one:

```lua
hl.window_rule({ match = { class = "^steam_app_captureone$" }, content = "none", float = true, fullscreen_state = 0 })
hl.window_rule({ match = { class = "^steam_app_captureone$", initial_title = "^Capture One$" }, float = false })
```

With it the main window tiles and Resource Hub floats at 902x622. That the monitor stays on through a longer session is not checked yet. It is a change to the desktop's own configuration, not to Halation.

## Testing without taking the screen

Capture One runs on an invisible X display: `Xvfb :77 -screen 0 1920x1080x24`, then `env -u WAYLAND_DISPLAY DISPLAY=:77 ./run`, driven with `xdotool`. OpenCL works there too. Without a window manager the main window is drawn at 1152x922 only.
