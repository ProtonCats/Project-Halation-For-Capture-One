# Troubleshooting

## Setup or run stopped with a message

Look for the words your terminal printed.

- **`missing required tools: ...`**: install the tools it names ([step 2](install.md#2-install-the-build-tools)), then run setup again.
- **`... remove <folder> before retrying`**: a folder no longer matches what setup built in it. Delete that folder, then run setup again. Never delete a finished prefix (`pfx`) for this.
- **`... was left as it is: ...`**: keep the folder. The text after the colon is the reason, for example that the app is open or an update is not finished. If the app no longer starts, open an issue before removing anything.
- **`a local installer file is required`**: the path after `./setup` must point to the installer `.exe`.
- **"Open With plugin could not be enabled"** in Capture One: that plugin needs Microsoft's .NET Framework 4.8; see the [reference](reference.md#optional-the-plugin-runtime). Click Cancel to go on without it.

## The account window crashes

The account window crashes on Bazzite. There is no fix yet. If you see it too, add your distribution, graphics card and the last lines from the terminal to [#21](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/21).

## Something else

[Ask in Discussions](https://github.com/ProtonCats/Project-Halation-For-Capture-One/discussions/categories/q-a), or [report a bug](https://github.com/ProtonCats/Project-Halation-For-Capture-One/issues/new?template=bug-report.md) with the output of `./setup` or `./run`. Remove user names, home paths, serial numbers and account details first.
