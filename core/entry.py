# SPDX-FileCopyrightText: 2026 ProtonCats and contributors
# SPDX-License-Identifier: MIT
"""One-command setup and profile launch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import struct
import time

from . import prefix, rebuild, runner, setup as profiles, vulkan

PROJECT_SLUG = "halation-layer"
REPO = Path(__file__).resolve().parents[1]
PINS = REPO / "core/runner/ge-proton11-12.json"
PROFILE = REPO / "profiles/captureone/profile.json"
LIB = Path("files/lib/wine/x86_64-windows")

OPENCL_HOST = Path("/etc/OpenCL/vendors")

def data_directory(value):
    if value:
        return Path(value).resolve()
    base = Path(os.environ["XDG_DATA_HOME"]) if os.environ.get("XDG_DATA_HOME") else Path.home() / ".local/share"
    return (base / PROJECT_SLUG).resolve()


class Outdated(Exception):
    """A finished step whose inputs changed since; its action brings it up to date."""


def partial(folder, reason="it is not as setup left it"):
    """Stop over a step that is not complete; a finished prefix is never named for removal."""
    if os.path.lexists(folder / profiles.MARKER):
        profiles.refuse(folder, reason)
    raise ValueError(f"incomplete or changed step; remove {folder} before retrying")


def executable(pfx, profile):
    root = profiles.install_path(pfx, profile["install_dir"]).resolve()
    target = (root / profile["program"]).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError("profile program must be an existing file inside install_dir")
    return target


def completed(folder, check):
    if not os.path.lexists(folder):
        return False
    try:
        if folder.is_symlink() or not folder.is_dir() or not check():
            partial(folder)
    except Outdated:
        return False
    except profiles.Refused:
        raise
    except (OSError, ValueError, KeyError, TypeError, SystemExit, struct.error, AttributeError) as error:
        partial(folder, f"it could not be checked: {error}")
    return True


class RunnerSet:
    """The folders of one built runner under root: how each is made, how it is checked, and what it was made from."""

    def __init__(self, root, base, pins, overlay=None, overlay_archive=None):
        self.root, self.base, self.pins = root, base, pins
        self.overlay = overlay
        self.overlay_archive = overlay_archive or (
            root / "overlays" / f"{overlay['sha256']}-overlay.tar.gz" if overlay else None)
        self.patches = runner.our_patches()
        self.pe_patches = runner.mode_patches(self.patches, "pe")
        self.unix_patches = runner.mode_patches(self.patches, "unix")
        self.dlls = {f"{dll}.dll" for _, names in self.pe_patches for dll in names}
        self.work, self.unix_work = root / "runner-work", root / "runner-work-unix"
        self.assembled = root / "runners/patched"
        self.pe_runner = root / "runners/patched-pe" if self.unix_patches else self.assembled
        if self.unix_patches:
            runner.unix_pins(pins)
        self.checked = []

    def inputs(self):
        contents = PINS.read_bytes()
        made = {"base": self.pins["ge_tag"], "pe": runner.patch_identity(contents, self.pe_patches),
                "unix": runner.patch_identity(contents, self.unix_patches, "unix") if self.unix_patches else None}
        if self.overlay:
            made["overlay"] = self.overlay["sha256"]
        return made

    def recorded(self):
        """What the finished runner says it was made from; None when there is none, or part of the record is gone."""
        manifest = self.assembled / "halation-runner.json"
        if not manifest.is_file():
            return None
        try:
            record = json.loads(manifest.read_bytes())
        except (OSError, ValueError):
            partial(self.assembled)
        if record.get("source") == "overlay":
            try:
                made = {"base": record["base"], "pe": record["pe_identity"],
                        "unix": record["unix"]["identity"] if "unix" in record else None,
                        "overlay": record["overlay_sha256"]}
                if not isinstance(made["base"], str) or not re.fullmatch("[0-9a-f]{64}", made["pe"]) \
                        or not re.fullmatch("[0-9a-f]{64}", made["overlay"]) \
                        or not (made["unix"] is None or re.fullmatch("[0-9a-f]{64}", made["unix"])):
                    raise ValueError("unexpected content")
            except (ValueError, KeyError, TypeError):
                partial(self.assembled)
            return made
        marker = self.work / ".patched"
        if not marker.is_file():
            return None
        pe = marker.read_text().strip()
        if not re.fullmatch("[0-9a-f]{64}", pe):
            partial(self.work)
        try:
            made = {"base": record["base"], "pe": pe, "unix": record["unix"]["identity"] if "unix" in record else None}
            if not isinstance(made["base"], str) or not (made["unix"] is None or re.fullmatch("[0-9a-f]{64}", made["unix"])):
                raise ValueError("unexpected content")
        except (ValueError, KeyError, TypeError):
            partial(self.assembled)
        return made

    def current(self):
        """True when the set is whole and made from today's inputs; a set that only differs from its record is refused."""
        self.checked = []
        if self.recorded() != self.inputs():
            return False
        for name, folder, check, _, _ in self.steps():
            start = time.monotonic()
            if not completed(folder, check):
                return False
            self.checked.append((name, time.monotonic() - start))
        return True

    def names(self):
        return [name for name in rebuild.NAMES if os.path.lexists(self.root / name)]

    def built(self):
        if (self.work / ".patched").read_text().strip() != runner.patch_identity(PINS.read_bytes(), self.pe_patches):
            return False
        for dll in self.dlls:
            runner.import_names(self.work / "out" / dll)
        return bool(self.dlls)

    def assembled_ok(self):
        manifest = json.loads((self.pe_runner / "halation-runner.json").read_bytes())
        if manifest["base"] != self.pins["ge_tag"] or manifest["patches"] != [p.name for p, _ in self.pe_patches]:
            return False
        if set(manifest["dlls"]) != self.dlls or prefix.runner_version(self.pe_runner) != prefix.runner_version(self.base):
            return False
        return all(item == {"sha256": runner.sha256(self.pe_runner / LIB / dll),
                            "replaces": runner.sha256(self.base / LIB / dll)}
                   and item["sha256"] == runner.sha256(self.work / "out" / dll)
                   for dll, item in manifest["dlls"].items())

    def unix_built(self):
        runner.verified_unix(PINS, self.unix_work, self.pe_runner)
        return True

    def unix_assembled(self):
        _, _, record = runner.verified_unix(PINS, self.unix_work, self.pe_runner)
        manifest = json.loads((self.assembled / "halation-runner.json").read_bytes())
        pe_manifest = json.loads((self.pe_runner / "halation-runner.json").read_bytes())
        if manifest["base"] != self.pins["ge_tag"] or manifest["dlls"] != pe_manifest["dlls"] \
                or manifest["patches"] != sorted(p.name for p, _ in self.patches) \
                or prefix.runner_version(self.assembled) != prefix.runner_version(self.base):
            return False
        if not all(runner.sha256(self.assembled / LIB / dll) == runner.sha256(self.pe_runner / LIB / dll) for dll in self.dlls):
            return False
        files = {relative: {"sha256": record["artifacts"][name], "replaces": runner.sha256(self.pe_runner / relative)}
                 for name, relative in runner.UNIX_FILES.items()}
        script = runner.allow_opencl((self.pe_runner / "proton").read_text()).encode()
        proton = {"sha256": hashlib.sha256(script).hexdigest(), "replaces": runner.sha256(self.pe_runner / "proton")}
        return manifest["unix"] == {**record, "files": files, "proton": proton} and all(
            runner.sha256(self.assembled / relative) == item["sha256"] for relative, item in files.items()) \
            and runner.sha256(self.assembled / "proton") == proton["sha256"]

    def overlay_assembled(self):
        manifest = json.loads((self.assembled / "halation-runner.json").read_bytes())
        expected = self.inputs()
        if manifest.get("source") != "overlay" or manifest.get("overlay_sha256") != expected["overlay"] \
                or manifest.get("pe_identity") != expected["pe"] or manifest.get("base") != self.pins["ge_tag"] \
                or manifest.get("patches") != sorted(p.name for p, _ in self.patches) \
                or set(manifest.get("dlls", {})) != self.dlls \
                or prefix.runner_version(self.assembled) != prefix.runner_version(self.base):
            return False
        if not all(item == {"sha256": runner.sha256(self.assembled / LIB / dll),
                            "replaces": runner.sha256(self.base / LIB / dll)}
                   for dll, item in manifest["dlls"].items()):
            return False
        if not self.unix_patches:
            return "unix" not in manifest
        unix = manifest.get("unix")
        if not isinstance(unix, dict) or unix.get("identity") != expected["unix"] \
                or unix.get("driver_version") != self.pins["unix"]["driver_version"]:
            return False
        files = {relative: {"sha256": runner.sha256(self.assembled / relative),
                            "replaces": runner.sha256(self.base / relative)}
                 for relative in runner.UNIX_FILES.values()}
        artifacts = {name: files[relative]["sha256"] for name, relative in runner.UNIX_FILES.items()}
        script = runner.allow_opencl((self.base / "proton").read_text()).encode()
        proton = {"sha256": hashlib.sha256(script).hexdigest(), "replaces": runner.sha256(self.base / "proton")}
        return unix == {"identity": expected["unix"], "driver_version": self.pins["unix"]["driver_version"],
                        "artifacts": artifacts, "files": files, "proton": proton} \
            and runner.sha256(self.assembled / "proton") == proton["sha256"]

    def steps(self):
        if self.overlay:
            return [
                ("overlay", self.assembled, self.overlay_assembled, runner.main,
                 ["apply-overlay", "--pins", str(PINS), "--overlay", str(self.overlay_archive),
                  "--base", str(self.base), "--out", str(self.assembled)]),
            ]
        steps = [
            ("build", self.work, self.built, runner.main, ["build", "--pins", str(PINS), "--work", str(self.work)]),
            ("assemble", self.pe_runner, self.assembled_ok, runner.main,
             ["assemble", "--pins", str(PINS), "--work", str(self.work), "--base", str(self.base), "--out", str(self.pe_runner)]),
        ]
        if self.unix_patches:
            steps.extend([
                ("build-unix", self.unix_work, self.unix_built, runner.main,
                 ["build", "--mode", "unix", "--pins", str(PINS), "--work", str(self.unix_work), "--base", str(self.pe_runner)]),
                ("assemble-unix", self.assembled, self.unix_assembled, runner.main,
                 ["assemble", "--mode", "unix", "--pins", str(PINS), "--work", str(self.unix_work),
                  "--base", str(self.pe_runner), "--out", str(self.assembled)]),
            ])
        return steps


def run_steps(steps, clear=None, advice=None):
    """Take each step that its check does not find complete.

    clear deletes an unfinished folder of a staged set, so that its step can be taken again; advice ends what is said
    when that fails. Without them an unfinished folder stops setup.
    """
    for name, folder, check, action, command in steps:
        start = time.monotonic()
        try:
            try:
                skipped = completed(folder, check)
            except ValueError:
                if not clear:
                    raise
                clear(folder)
                skipped = False
            if not skipped:
                try:
                    code = action(command)
                except SystemExit as stop:  # a message instead of a code
                    if not advice or not stop.code:
                        raise
                    print(stop.code, file=sys.stderr)
                    code = 1
                finished = os.path.lexists(folder / profiles.MARKER)
                if code:
                    end = f"; {advice}" if advice else "" if finished else f"; remove {folder} before retrying"
                    raise ValueError(f"{name} failed with exit {code}{end}")
                if clear and not whole(folder, check):
                    raise ValueError(f"{name} did not pass its check; {advice}")
                if not completed(folder, check):
                    if finished:
                        raise ValueError(f"{folder} changed again while setup ran; run setup again")
                    partial(folder)
        except BaseException:
            print(f"{name}: failed ({time.monotonic() - start:.1f}s)", file=sys.stderr)
            raise
        print(f"{name}: {'verified, skipped' if skipped else 'complete'} ({time.monotonic() - start:.1f}s)", flush=True)


def whole(folder, check):
    try:
        return completed(folder, check)
    except ValueError:
        return False


def renew(data, live, pfx):
    """Build today's runner beside the one in use and put it in its place."""
    rebuild.check_folders(data)
    before, (stamp, name) = live.recorded(), prefix.runner_version(live.base)
    if os.path.lexists(pfx / profiles.MARKER) and not prefix.forward_ok(pfx, stamp):
        last = prefix.runner_history(pfx)["runner"]
        raise ValueError(f"{pfx} was last used by {last}, newer than {name}; the runner in use is unchanged, update Halation")
    staged = RunnerSet(data / rebuild.STAGING, live.base, live.pins, overlay=live.overlay,
                       overlay_archive=live.overlay_archive)
    journal = rebuild.state(data)
    resumed = journal and journal["state"] in ("building", "ready") and journal["inputs"] == live.inputs()
    if not resumed:
        rebuild.discard(data)
    rebuild.check_space(data, first_set=2 * 10**9 if live.overlay else rebuild.FIRST_SET)
    if live.overlay:
        overlay_dir = live.overlay_archive.parent
        def overlay_fetched():
            if live.overlay_archive.is_symlink():
                raise ValueError(f"unsafe cached overlay: {live.overlay_archive}")
            if not os.path.lexists(live.overlay_archive):
                raise Outdated
            return live.overlay_archive.is_file() and runner.sha256(live.overlay_archive) == live.overlay["sha256"]
        run_steps([("fetch-overlay", overlay_dir, overlay_fetched, runner.main,
                    ["fetch-overlay", "--pins", str(PINS), "--dest", str(overlay_dir)])])
    if resumed:
        rebuild.resume(data)
    else:
        rebuild.begin(data, live.inputs())
    run_steps(staged.steps(), lambda folder: rebuild.clear(data, str(folder.relative_to(staged.root))),
              "the runner in use is unchanged, run setup again" if live.assembled.is_dir() else "run setup again")
    rebuild.ready(data, staged.names())
    process = prefix.in_use(pfx)
    if process:
        raise ValueError(f"the new runner is ready, but a program still runs in the prefix ({process}); close the app and run setup again")
    start = time.monotonic()
    rebuild.switch(data)
    try:
        if not live.current():
            raise ValueError("it is not whole")
    except (OSError, ValueError, KeyError, TypeError, SystemExit) as error:
        rebuild.undo(data)
        raise ValueError(f"the new runner did not pass its check in place ({error}); the one before it is back") from None
    rebuild.discard(data)
    print(f"switch: complete ({time.monotonic() - start:.1f}s)", flush=True)
    if before and before["base"] != name:
        for folder in sorted((data / "runners").iterdir()):
            if folder not in (live.base, live.pe_runner, live.assembled) and release(folder) == before["base"]:
                print(f"{folder} ({before['base']}) is no longer used and can be deleted", flush=True)


def release(folder):
    """The release an unpacked runner says it is, None for any other folder."""
    try:
        return (folder / "version").read_text().split()[1]
    except (OSError, ValueError, IndexError):
        return None


def setup_main(argv=None):
    parser = argparse.ArgumentParser(description="Prepare the pinned runner and apply the profile")
    parser.add_argument("installer")
    parser.add_argument("--data")
    parser.add_argument("--profile", help="another app's profile.json; give each app its own --data")
    parser.add_argument("--build-from-source", action="store_true",
                        help="compile the Wine patches locally instead of applying a prebuilt overlay")
    args = parser.parse_args(argv)
    try:
        pins_bytes = PINS.read_bytes()
        pins = json.loads(pins_bytes)
        overlay = None if args.build_from_source else runner.overlay_pins(pins)
        if overlay:
            patches = runner.our_patches()
            pe_id = runner.patch_identity(pins_bytes, runner.mode_patches(patches, "pe"), "pe")
            unix_patches = runner.mode_patches(patches, "unix")
            unix_id = runner.patch_identity(pins_bytes, unix_patches, "unix") if unix_patches else None
            if ("pe_identity" in overlay and overlay["pe_identity"] != pe_id) \
                    or ("unix_identity" in overlay and overlay["unix_identity"] != unix_id):
                raise ValueError("local patches or pins differ from the pinned overlay; pass --build-from-source to compile locally")
            if not shutil.which("umu-run"):
                raise ValueError("missing required tools: umu-run. docs/install.md lists one command per distribution that installs them all")
        else:
            missing = [name for name in runner.TOOLS + runner.UNIX_TOOLS + ["umu-run"] if not shutil.which(name)]
            if not runner.llvm_ar():
                missing.append("llvm-ar")
            lacking = runner.missing_packages()
            if missing or lacking:
                raise ValueError("; ".join(["missing required tools: " + ", ".join(missing)] * bool(missing)
                                           + ["missing development packages (pkg-config names): " + ", ".join(lacking)] * bool(lacking))
                                 + ". docs/install.md lists one command per distribution that installs them all")
        installer = Path(args.installer).resolve()
        if not installer.is_file():
            raise ValueError("a local installer file is required")
        data = data_directory(args.data)
        profile_file = Path(args.profile).resolve() if args.profile else PROFILE
        raw = profile_file.read_bytes()
        profile, digest = profiles.load_profile(raw), hashlib.sha256(raw).hexdigest()
        base, pfx = data / "runners" / pins.get("ge_asset", pins["ge_tag"]), data / "pfx"

        def fetched():
            return prefix.runner_version(base)[1] == pins["ge_tag"]

        def applied():
            if not os.path.lexists(pfx / profiles.MARKER):
                return False
            if profiles.examine(pfx, profile, digest, live.assembled).outdated:
                raise Outdated
            return True

        live = RunnerSet(data, base, pins, overlay=overlay)
        with rebuild.lock(data):
            rebuild.recover(data)
            profiles.recover_marker(pfx)  # before the runner: by the record it is known not to be older than the last one
            run_steps([("fetch", base, fetched, runner.main, ["fetch", "--pins", str(PINS), "--dest", str(base.parent)])])
            if live.current():
                for name, seconds in live.checked:
                    print(f"{name}: verified, skipped ({seconds:.1f}s)", flush=True)
                rebuild.discard(data)
            else:
                renew(data, live, pfx)
            run_steps([("prefix", pfx, applied, profiles.main,
                        ["apply", "--profile", str(profile_file), "--runner", str(live.assembled), "--prefix", str(pfx),
                         "--installer", str(installer)])])
        return 0
    except (OSError, ValueError, KeyError, TypeError, SystemExit) as exc:
        if isinstance(exc, SystemExit) and not isinstance(exc.code, str):
            raise
        print(f"setup: {exc}", file=sys.stderr)
        return 2


def opencl_vendors(data):
    """A copy of the host's OpenCL ICD list, Mesa's rusticl left out; None when the host lists none.

    Only what differs is written, each file in one step: another launch may be reading the list right now.

    The runtime container Proton starts in has no ICD list of its own, so Wine's opencl finds no platform without it.
    """
    icds = sorted(p for p in OPENCL_HOST.glob("*.icd") if p.is_file() and not p.name.startswith("rusticl")) \
        if OPENCL_HOST.is_dir() else []
    target = data / "opencl-vendors"
    if target.is_symlink():
        raise ValueError(f"{target} must not be a symlink")
    target.mkdir(parents=True, exist_ok=True)
    listed = {icd.name: icd.read_bytes() for icd in icds}
    for old in target.glob("*.icd"):
        if old.name not in listed:
            old.unlink(missing_ok=True)
    for name, data in listed.items():
        copy = target / name
        if copy.is_symlink() or not copy.is_file() or copy.read_bytes() != data:
            profiles.replace_file(copy, data)
    return target if icds else None


def windows_path(name):
    """A file or folder of this computer as programs in the prefix see it, through Wine's Z: drive."""
    if not name:
        raise ValueError(f"no such file: {name}")
    path = os.path.abspath(name)
    if not os.path.exists(path):
        raise ValueError(f"no such file: {name}")
    return "Z:" + path.replace("/", "\\")


def saved_dpi(pfx):
    """The DPI the prefix draws with; 96, Windows' 100 %, when it names none."""
    user_reg = pfx / "user.reg"
    if not user_reg.is_file():
        return 96
    section = ""
    for line in user_reg.read_text(errors="replace").splitlines():
        if line.startswith("["):
            section = line.partition("]")[0].lower()
        elif section == r"[control panel\\desktop" and line.lower().startswith('"logpixels"=dword:'):
            try:
                return int(line.rpartition(":")[2], 16)
            except ValueError:
                return 96
    return 96


def percentage(text):
    if not (text.isdecimal() and 100 <= int(text) <= 400):
        raise argparse.ArgumentTypeError(f"a whole number from 100 to 400, not {text!r}")
    return int(text)


def set_scale(runner_dir, pfx, install_dir, percent):
    """Draw programs in the prefix at percent of Windows' normal size, from their next start."""
    dpi = round(96 * percent / 100)
    if saved_dpi(pfx) == dpi:
        return
    if not prefix.ready(pfx):
        raise ValueError(f"{pfx} is not a ready prefix; run setup first")
    stamp, name = prefix.runner_version(runner_dir)
    if not prefix.forward_ok(pfx, stamp):
        last = prefix.runner_history(pfx)["runner"]
        raise ValueError(f"{pfx} was last used by {last}, newer than {name}; runner moves are forward only")
    process = prefix.in_use(pfx)
    if process:
        raise ValueError(f"close the app before changing its scale ({process} still runs in the prefix)")
    print(f"run: setting the scale to {percent} %, this can take 15 seconds", file=sys.stderr, flush=True)
    def write(step):
        prefix.record_runner(pfx, stamp, name)
        step(["reg", "add", "HKCU\\Control Panel\\Desktop", "/v", "LogPixels", "/t", "REG_DWORD", "/d", str(dpi), "/f"],
             quiet=True)
    profiles.windows(runner_dir, pfx, install_dir, write)


def run_main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    boundary = argv.index("--") if "--" in argv else len(argv)
    parser = argparse.ArgumentParser(description="Launch the installed profile")
    parser.add_argument("files", nargs="*", help="files to open in the program, such as a catalog or a session")
    parser.add_argument("--scale", type=percentage, metavar="PERCENT",
                        help="size of the interface, 100 to 400; kept for later starts")
    parser.add_argument("--data")
    parser.add_argument("--profile", help="the profile.json that setup was given")
    parser.add_argument("--display", choices=["x11", "wayland"], default="x11")
    parser.add_argument("--renderer", choices=["default", "dxvk", "wined3d"], default="default",
                        help="default is DXVK, or Wine's own Direct3D where no graphics card can run DXVK")
    parser.add_argument("--swap", action="store_true", help="let the program be swapped out")
    args = parser.parse_args(argv[:boundary])
    try:
        data = data_directory(args.data)
        profile_file = Path(args.profile).resolve() if args.profile else PROFILE
        raw = profile_file.read_bytes()
        profile = profiles.load_profile(raw)
        journal = None
        if os.path.lexists(data / rebuild.STAGING):
            try:
                journal = rebuild.state(data)
            except (OSError, ValueError, KeyError, TypeError):
                journal = None  # staging that run cannot read must not stop the launch; setup says what is wrong with it
        if journal and journal["state"] in ("switching", "undoing"):
            with rebuild.lock(data):  # setup was stopped in the middle of a switch, or of the undo after a failed one
                rebuild.recover(data)
        program = executable(data / "pfx", profile)
        profiles.follow(data / "pfx", data / "runners/patched", raw, rebuild.lock(data),
                        lambda text: print(f"run: {text}", file=sys.stderr, flush=True))
        files = [windows_path(name) for name in args.files]
        if args.scale:
            with rebuild.lock(data):
                set_scale(data / "runners/patched", data / "pfx", profile["install_dir"], args.scale)
        vendors = opencl_vendors(data)
        if vendors is None:
            print("run: the host lists no OpenCL driver (/etc/OpenCL/vendors); image processing stays on the CPU",
                  file=sys.stderr)
        renderer = args.renderer
        if renderer == "default" and (why := vulkan.dxvk_unsupported()):
            print(f"run: {why}; using Wine's own Direct3D (--renderer dxvk overrides this)", file=sys.stderr)
            renderer = "wined3d"
        return prefix.main(["run", "--runner", str(data / "runners/patched"), "--prefix", str(data / "pfx"),
                            "--profile", str(profile_file), "--display", args.display,
                            *(["--opencl-vendors", str(vendors)] if vendors else []),
                            *(["--wined3d"] if renderer == "wined3d" else []),
                            *(["--swap"] if args.swap else []),
                            *(["--join"] if prefix.in_use(data / "pfx") else []),
                            "--", str(program), *files, *argv[boundary + 1:]])
    except (OSError, ValueError, KeyError, TypeError, SystemExit) as exc:
        if isinstance(exc, SystemExit) and not isinstance(exc.code, str):
            raise
        print(f"run: {exc}", file=sys.stderr)
        return 2
