# Developer notes

[Leia em português do Brasil](DEVELOPING.pt-BR.md)

These notes are for rebuilding the portable packages. End users should follow [README.md](README.md).

This repository does not compile Zed. It downloads the official Windows installers from [zed-industries/zed](https://github.com/zed-industries/zed/releases), extracts them, and adds portable launchers.

## Versioning

The extra digit defaults to `0` in [`portable-build`](portable-build). Increment it when publishing another package of the same official Zed version.

## Build locally

Python 3.10 or newer is required. The scripts run on Linux or Windows.

```bash
python scripts/build_portable.py --version latest --arch all --dry-run
python scripts/build_portable.py --version latest --arch x86_64
python -m unittest discover -s tests -v
```

On Windows PowerShell:

```powershell
.\scripts\build-portable.ps1 -Version latest -Arch x86_64
```

Outputs go to `dist/`.

## GitHub Actions and releases

[`.github/workflows/build-portable.yml`](.github/workflows/build-portable.yml) runs tests on Ubuntu and builds both Windows zips on `windows-latest`.

- Pull requests build packages and do not publish a release.
- A push to `main` publishes a GitHub Release tagged with the portable version, such as `1.33.0.0`.
- A manual run can publish when **Publish a GitHub Release** is enabled. GitHub allows that only after this workflow is on the default branch.
- If that portable version already exists, the workflow leaves the release unchanged.
