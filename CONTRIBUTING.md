# Contributing to Halation

**Halation is meant to be built on.** Fork it, branch it, improve it. Fixes, profiles for other apps, documentation and plain test reports are all welcome, and so are long-running community branches for bigger experiments.

## Ground rules for every contribution

These keep Halation clean and open. A pull request that breaks one is closed, however good the code.

- **No Capture One files.** No installer, library, model, colour profile or icon, and no screenshot that shows an account or a catalog.
- **No reverse-engineered material.** No decompiled or disassembled Capture One code, and no notes taken from it. Fixes come from public Microsoft and Wine documentation, open-source code under a compatible licence, and what you observe a program do on Windows and under Wine.
- **Licensing stays untouched.** Nothing may read, emulate, skip or patch sign-in, trial, activation or machine checks.
- **The install folder stays untouched.** A fix lives in the runner, the prefix registry or the launch environment.
- **Every Wine fix stands on its own.** It comes with a small program in `repro/` that shows the behaviour without Capture One, on Windows and under Wine. A patch that only makes the source compile has `-Build-` in its name and needs none.

## Report a test run

A run on a machine unlike the maintainer's is the most useful thing anyone can send. Open an issue with:

- the distribution and version, the desktop or compositor, and the session type (Wayland or X11);
- the GPU and its driver version;
- the Capture One version and the output of `./setup`;
- what you did, what you expected and what you saw.

Remove user names, home paths, serial numbers and account details before posting.

## Fix a Wine bug

1. **Search first.** WineHQ Bugzilla, Wine merge requests and the GE-Proton issues often have a fix or a lead; a backport of an upstream commit beats new code.
2. **Show the bug on its own.** Add a program under `repro/` (the existing ones are small .NET programs; the .NET 10 SDK builds all the .NET 8/10 probes, and with the .NET 8 SDK all but `p1b-wpf-resize`, `p5-dialog`, `p5b-dialog-com`; `p7-stlclr-load` targets .NET Framework 4.7.2 on purpose and needs Windows or .NET Framework 4.7.2 reference assemblies) that behaves one way on Windows and another under Wine.
3. **Write the patch** in `patches/` as `NNNN-component-Summary.patch`, with an SPDX header (LGPL-2.1-or-later) and a message that says what Windows does, what Wine did, and which repro program shows it.
4. **Add a test** under `tests/` and run `python3 -m unittest discover -s tests`.

## Bring another app

A new app needs `profiles/<app>/profile.json` and a `README.md` beside it that explains each setting and what it fixes, as `profiles/captureone/` does. The profile schema is documented in `core/setup.py`. Name the profile to both commands, and give each app a data folder of its own:

```sh
./setup --profile profiles/<app>/profile.json --data ~/.local/share/<app> "<the app's installer>"
./run --profile profiles/<app>/profile.json --data ~/.local/share/<app>
```

Without `--profile` both use Capture One's.

## Where things are

```text
core/       setup, launch and runner pieces any Windows app can use
profiles/   what is specific to one app (captureone/)
patches/    Wine patches (LGPL-2.1-or-later)
repro/      small Windows programs that show a Wine behaviour on their own
tests/      tests for everything above (python3 -m unittest discover -s tests)
tools/      the leak check and push helpers
docs/       the reference and the guides and their images
LICENSES/   licence texts
```

## Code and commits

- Every file carries an SPDX header: MIT for own code, LGPL-2.1-or-later for Wine patches.
- Keep commits small, with messages that say what changed and why.
- The test suite passes before a pull request.
- Run `tools/install-hooks` once; every push then runs the leak check (`tools/prepush.py`), which refuses files outside the allow-list, binaries, key and token shapes and oversized files. It needs two things from you:
  - **A mail address that may be public.** Each commit carries the one git is set to. GitHub gives you a noreply address for this (Settings, Emails): `git config user.email "<your noreply address>"`. Commits you already made still carry the old one, also in their sign-off; `git reset --soft origin/main` and a new `git commit -s` replace them.
  - **A list of your own private words,** such as your real name or your computer's name, one per line, in a file outside the repository: `export HALATION_FORBIDDEN=<that file>`. The check refuses a push without it.

## Sign your commits

Every commit carries a `Signed-off-by` line (`git commit -s`). It certifies the [Developer Certificate of Origin 1.1](https://developercertificate.org/): you wrote the change, or have the right to submit it under the project's licences. Your sign-off also confirms the change follows the ground rules above.

## Conduct

Everyone taking part follows the [Code of Conduct](.github/CODE_OF_CONDUCT.md).

## Forks and branches

**To send a fix,** fork the repository on GitHub and work on a branch in your fork:

```sh
git clone https://github.com/<your GitHub name>/Project-Halation-For-Capture-One.git halation
cd halation
git switch -c <a short name for the fix>
# make the change, run the tests, then:
git add <the files you changed>
git commit -s
git push -u origin HEAD
```

Then open a pull request against `main` here. The maintainer, ProtonCats, reads every one and decides what goes in. For anything bigger than a fix, open an issue first, so you don't spend a weekend on something that doesn't fit.

**To keep a version of your own,** go ahead; the licences allow it. They ask you to keep the copyright and licence notices, and changes to the Wine patches stay under the LGPL. One request on top, which the licences don't make: give it another name and say that it is based on Halation, so people know whose version they have and where to report a bug. If a fix in it would help everyone, please send it back here too.

**A larger experiment** (a Wayland-first runner, tuning for AMD or Intel GPUs, another app's profile) can live as a community branch: open an issue to propose it, and it gets its own branch here.
