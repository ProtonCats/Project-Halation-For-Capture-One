# How Halation works

Capture One is a Windows program. Wine runs Windows programs on Linux, and Proton is the version of Wine that Valve made for games. Halation takes one fixed release of GE-Proton, a community build of it, repairs the parts Capture One needs, and leaves Capture One itself alone.

## What the two commands do

- **`setup`** fetches the pinned GE-Proton release, rebuilds only the Wine libraries that `patches/` changes, and lays them over the runner. It then creates one Windows prefix, applies the app's profile (Windows version, library overrides, a few registry values) and runs your installer silently.
- **`run`** starts the app through `umu-run` with the profile's environment, passes the host's OpenCL drivers in, and checks the install folder before and after.
- **Everything else is upstream:** Wine, DXVK and vkd3d-proton come with GE-Proton; Halation pins a release and changes only what its patches name.

The [technical reference](reference.md) has each step in detail.

## What Halation won't do

| Rule | What it means | Enforced by |
|---|---|---|
| **The install folder is never modified** | Fixes live in the runner, the prefix or the launch environment, never in the app's files. | A hash of the install tree before and after every setup step and launch (`core/treehash.py`). A change fails it, except the app's own update during a launch, known by a higher program version. |
| **Licensing is never touched** | Sign-in, trial, activation and machine checks run exactly as shipped. No code reads, emulates, skips or patches them. | Profile entries that touch authentication or licensing are refused (`core/setup.py`). |
| **You bring the software** | Setup installs the copy you downloaded. Halation never downloads, mirrors or links it. | `./setup` takes a local installer and nothing else. |
| **Every fix stands on its own** | Each Wine fix ships with a small Windows program that shows the bug without Capture One, so anyone can check it and report it to Wine. | `repro/`, one program per behaviour. |
| **Nothing private leaves** | Logs, traces and machine details stay on the machine that made them. | Every push runs a leak check over each commit, message, path and ref (`tools/prepush.py`). |

## The thirteen Wine fixes

Each one comes with a small program that shows the bug without Capture One.

| Patch | What it fixes | Shown by |
|---|---|---|
| `0001` mscms | `GetStandardColorSpaceProfileW` reports the size a caller must allocate | `repro/p4-colour` |
| `0002` comdlg32 | The file dialog returns its folder view through `QueryService` | `repro/p5b-dialog-com` |
| `0003` shell32 | `IFolderView2::GetSelection`, so a picked folder comes back to the app | `repro/p5b-dialog-com` |
| `0004` shell32 | `SHCreateItemWithParent` | `repro/p5b-dialog-com` (`--item`) |
| `0005` mscms | The WCS default display profile lookups, so programs see the monitor's colour profile | `repro/p4-colour` (`--wcs`) |
| `0006` winex11 | No crash when an input device disappears while Wine reads its button map | `repro/p1d-wpf-input` (device churn) |
| `0007` winex11 | An OpenGL child of a layered window no longer ends the program, and is drawn with the window's alpha | `repro/p10-layered-child` |
| `0008` winex11 | Constant layered alpha applied in the window surface, so helper windows are see-through on X11 | `repro/p8-layered-alpha` |
| `0009` winewayland | The layered alpha survives a change of surface role on Wayland | `repro/p8-layered-alpha` |
| `0010` winex11, winewayland | Near-invisible layered windows (constant alpha below 8) stay unmapped, so they take no pointer input and draw no blurred band | `repro/p8-layered-alpha` |
| `0011` winex11 | A window hidden right after it is shown stays hidden (backport of Wine `2b05f63811`) | `repro/p9-show-hide` |
| `0012` wined3d | Partial copy presents are shown as full frames, so GPU-drawn windows draw completely | `repro/p1d-wpf-input` (`--autotype`) |
| `0013` win32u | A window class that goes away while another thread looks classes up no longer hangs a 64-bit program (Wine's own fix) | `repro/p15-class-race` |

One more patch, `0014`, fixes nothing you can see: it lets the runner compile on systems with libxkbcommon older than 1.8, such as Ubuntu 24.04.

Patches are LGPL-2.1-or-later, as Wine is. Each one's test program is ready for a WineHQ bug report.


## Questions

### Is there a Linux version of Capture One?

Not a native one: Capture One's desktop editions are for Windows and macOS. Halation runs the Windows edition on Linux through Proton and Wine, with no virtual machine and no Windows installation.

### Do I need a licence?

Yes, your own licensed copy of Capture One. Halation installs the copy you downloaded and leaves sign-in and activation to the app.

### Why not plain Wine?

Capture One trips over several Wine bugs: colour profile lookups, file dialogs, helper windows and input devices. Halation pins a GE-Proton release, adds fixes for those bugs, and sets up the prefix the way the app needs it.
