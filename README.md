# Zed Editor Portable

[Leia em português do Brasil](README.pt-BR.md)

This project builds a **portable Windows package of [Zed](https://zed.dev/)** from official Zed releases. It does not fork or recompile the editor. Each package is produced from the official Windows installer published at [zed-industries/zed](https://github.com/zed-industries/zed/releases).

The result is a zip archive that you extract and run. There is no setup wizard, and the included launchers keep settings, extensions, and logs in a local `data` folder.

## Why extract the official installer

Two approaches were evaluated against the current official Windows artifacts:

1. **Compile Zed from source.** This needs Rust, Visual Studio or MSVC Build Tools, the Windows SDK, CMake, and Zed's own Windows bundling steps (ConPTY, CLI helper, explorer extension, Inno Setup). It is slow, brittle across toolchain changes, and would produce unofficial binaries.
2. **Extract the official Windows installer.** Current stable releases ship `Zed-x86_64.exe` and `Zed-aarch64.exe`. Those files are Inno Setup 6.4.3 installers, not zip archives. Unpacking the 1.33.0 x86_64 installer yields a complete application tree:
   - `Zed.exe`
   - `conpty.dll`
   - `bin/zed.exe` and `bin/zed`
   - `tools/auto_update_helper.exe`
   - `x64/OpenConsole.exe` and `arm64/OpenConsole.exe`
   - `appx/` explorer-extension files

Scoop already installs official Zed by extracting this same installer. Extraction therefore produces the same files a normal install would copy, without compiling Zed and without running the setup UI.

**This project extracts the official installer.** Compiling from source is unnecessary for a working portable tree and would add ongoing maintenance with no packaging benefit.

## Versioning

Portable versions are the official Zed version plus one extra digit that identifies this project's build of that release.

| Official Zed | First portable build | Later rebuild of the same official release |
| --- | --- | --- |
| `1.33.0` | `1.33.0.0` | `1.33.0.1`, `1.33.0.2`, … |

- The extra digit defaults to `0` for the first build of an official version.
- The default lives in the [`portable-build`](portable-build) file.
- Pass `--portable-build 1` (or set `portable-build` to `1`) when this repository ships another package of the same official version.

Artifact names include the portable version and architecture, for example:

```text
zed-portable-1.33.0.0-windows-x86_64.zip
zed-portable-1.33.0.0-windows-aarch64.zip
```

## How the portable build is produced

1. Resolve a chosen official release, or the latest stable release, from the GitHub API.
2. Download the matching official installer (`Zed-x86_64.exe` or `Zed-aarch64.exe`).
3. Verify the installer SHA-256 against the digest published by GitHub.
4. Unpack the Inno Setup payload with a pinned [innoextract](https://github.com/crazy-max/innoextract) 1.13.0 build, which supports the Inno Setup 6.4.3 format used by current Zed installers.
5. Merge the installer's `{app}` and install-directory files into one tree, matching a normal Zed installation layout.
6. Check that the required binaries are present and that `Zed.exe` matches the requested architecture.
7. Add portable launchers, a default `data/config/settings.json` with `"auto_update": false`, `VERSION.txt`, `NOTICE.txt`, and the Zed license files.
8. Write the zip archive and a `.sha256` checksum file.

The official binaries are redistributed unmodified. This project is unofficial and is not affiliated with Zed Industries.

## Requirements

- Python 3.10 or newer
- Network access to GitHub
- Windows, or Linux for packaging and dry-runs

The packaging script runs on Linux and Windows. Launching the produced editor requires Windows.

GitHub Actions uses a Windows runner so the published pipeline builds the real Windows artifacts.

## Run the stack

From the repository root:

```bash
# Show the plan for the latest official release without downloading the installer
python scripts/build_portable.py --version latest --arch all --dry-run

# Package the latest official x86_64 release as portable version <official>.0
python scripts/build_portable.py --version latest --arch x86_64

# Package a specific official version for both Windows architectures
python scripts/build_portable.py --version 1.33.0 --arch all

# Rebuild the same official version with the next portable digit
python scripts/build_portable.py --version 1.33.0 --arch x86_64 --portable-build 1
```

On Windows PowerShell:

```powershell
.\scripts\build-portable.ps1 -Version latest -Arch x86_64
.\scripts\build-portable.ps1 -Version 1.33.0 -Arch all -DryRun
```

Outputs are written to `dist/`.

### GitHub Actions

The workflow [`.github/workflows/build-portable.yml`](.github/workflows/build-portable.yml):

- runs unit tests and a dry-run on Ubuntu
- builds x86_64 and aarch64 portable zips on `windows-latest`
- uploads the zip files as workflow artifacts
- publishes a GitHub Release after a successful build on `main`, or after a manual run with **Publish a GitHub Release** enabled

It runs on pull requests, pushes to `main`, and manual dispatch. Pull requests build the packages and do not publish a release. Manual runs can choose the official version, architecture, and portable build digit.

### GitHub Releases

Published packages appear on this repository's [Releases](https://github.com/jairbj/zed-editor-portable/releases) page.

- The release tag and title use the portable version, for example `1.33.0.0`.
- Each release attaches the x86_64 and aarch64 zip archives and their `.sha256` checksum files.
- A push to `main` publishes the latest official Zed version using the extra digit in [`portable-build`](portable-build).
- A manual **workflow_dispatch** run publishes only when `publish_release` is enabled. Use that to package a specific official version or a later rebuild such as `1.33.0.1`.
- If a release with that portable version already exists, the workflow leaves it unchanged. Increment `portable-build` or pass a new `--portable-build` value to publish another package of the same official version.

GitHub can start `workflow_dispatch` only after this workflow file is on the default branch. Until then, pushes to `main` after merge are the automatic publish path.

## Use a portable package

1. Extract the zip.
2. Start Zed with `zed-portable.cmd`.
3. Use `zed-cli.cmd` when you want the `zed` command-line interface.

`zed-portable.cmd` launches:

```bat
Zed.exe --user-data-dir "%~dp0data"
```

That keeps configuration in `data\config` and application data such as extensions and logs in `data\`. Starting `Zed.exe` directly uses Zed's normal per-user Windows folders instead.

Zed does not currently switch into portable mode just because a `data` folder exists, so use the included launchers. Auto-update is disabled in the default portable settings so the official updater does not replace this extracted tree with a regular installation.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

This repository keeps Zed's original license terms. Zed source code is licensed primarily under GPL-3.0-or-later, with Apache-2.0 components where marked.

- [`LICENSE`](LICENSE) summarizes those terms and the upstream copyright notice
- [`LICENSE-GPL`](LICENSE-GPL) is the GNU General Public License version 3 from [zed-industries/zed](https://github.com/zed-industries/zed/blob/main/LICENSE-GPL)
- [`LICENSE-APACHE`](LICENSE-APACHE) is the Apache License 2.0 text and `Copyright 2022 - 2025 Zed Industries, Inc.` notice from [zed-industries/zed](https://github.com/zed-industries/zed/blob/main/LICENSE-APACHE)

Each portable package includes the same license files and a `NOTICE.txt`. This project is unofficial and is not affiliated with Zed Industries.
