#!/usr/bin/env python3
"""Build a portable Windows package from an official Zed installer."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_REPO = "zed-industries/zed"
GITHUB_API = "https://api.github.com"
INNOEXTRACT_VERSION = "1.13.0"
INNOEXTRACT_RELEASE = (
    f"https://github.com/crazy-max/innoextract/releases/download/v{INNOEXTRACT_VERSION}"
)
INNOEXTRACT_ASSETS = {
    ("linux", "x86_64"): (
        "innoextract-linux-amd64",
        "c898db2ecc282ff8d943e9868d03dd6f1fc6069ddd40430341b211f93826b360",
    ),
    ("linux", "aarch64"): (
        "innoextract-linux-arm64",
        "e3852c6225f1b6043025fbfb459d6f8c38c5418f6c3a18720f525a0161d37969",
    ),
    ("windows", "x86_64"): (
        "innoextract-windows-amd64.exe",
        "5700fb1e82e6812bb341b964470537161e07a127d29eecfe176f5198cf215a59",
    ),
}

ARCH_ASSETS = {
    "x86_64": "Zed-x86_64.exe",
    "aarch64": "Zed-aarch64.exe",
}
PE_MACHINES = {
    "x86_64": 0x8664,
    "aarch64": 0xAA64,
}
REQUIRED_FILES = {
    "x86_64": (
        "Zed.exe",
        "conpty.dll",
        "bin/zed.exe",
        "bin/zed",
        "tools/auto_update_helper.exe",
        "x64/OpenConsole.exe",
        "arm64/OpenConsole.exe",
        "appx/zed_explorer_command_injector.appx",
        "appx/zed_explorer_command_injector.dll",
    ),
    "aarch64": (
        "Zed.exe",
        "conpty.dll",
        "bin/zed.exe",
        "bin/zed",
        "tools/auto_update_helper.exe",
        "arm64/OpenConsole.exe",
        "appx/zed_explorer_command_injector.appx",
        "appx/zed_explorer_command_injector.dll",
    ),
}
INSTALL_PREFIXES = ("app", "code$GetInstallDir", "{app}")
OFFICIAL_VERSION_RE = re.compile(r"^v?(\d+\.\d+\.\d+)$")
PORTABLE_RELEASE_TAG_RE = re.compile(r"^(\d+\.\d+\.\d+)\.\d+$")
USER_AGENT = "zed-editor-portable-build"


class BuildError(RuntimeError):
    """Raised when the portable build cannot continue."""


def log(message: str) -> None:
    print(message, flush=True)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_official_version(value: str) -> str:
    match = OFFICIAL_VERSION_RE.fullmatch(value.strip())
    if not match:
        raise BuildError(
            f"Official version must look like 1.33.0 or v1.33.0, got {value!r}"
        )
    return match.group(1)


def portable_version(official_version: str, portable_build: int) -> str:
    if portable_build < 0:
        raise BuildError("Portable build number must be 0 or greater")
    return f"{normalize_official_version(official_version)}.{portable_build}"


def official_version_from_portable_tag(tag: str) -> str | None:
    match = PORTABLE_RELEASE_TAG_RE.fullmatch(tag.strip())
    if not match:
        return None
    return match.group(1)


def portable_release_covers_official(tag: str, official_version: str) -> bool:
    return official_version_from_portable_tag(tag) == normalize_official_version(
        official_version
    )


def any_portable_release_covers_official(
    tags: list[str], official_version: str
) -> bool:
    official = normalize_official_version(official_version)
    return any(portable_release_covers_official(tag, official) for tag in tags)


def read_default_portable_build(repo_root: Path = REPO_ROOT) -> int:
    path = repo_root / "portable-build"
    if not path.is_file():
        return 0
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return 0
    try:
        value = int(raw)
    except ValueError as exc:
        raise BuildError(f"{path} must contain an integer, got {raw!r}") from exc
    if value < 0:
        raise BuildError(f"{path} must be 0 or greater")
    return value


def github_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def http_get_json(url: str) -> Any:
    request = urllib.request.Request(url, headers=github_headers())
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise BuildError(f"GitHub API request failed ({exc.code}): {url}") from exc
    except urllib.error.URLError as exc:
        raise BuildError(f"Network error while requesting {url}: {exc}") from exc


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    tmp_path = destination.with_suffix(destination.suffix + ".tmp")
    try:
        with urllib.request.urlopen(request, timeout=120) as response, tmp_path.open(
            "wb"
        ) as handle:
            shutil.copyfileobj(response, handle)
        tmp_path.replace(destination)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def is_stable_release(release: dict[str, Any]) -> bool:
    return not release.get("draft") and not release.get("prerelease")


def resolve_release(version: str) -> dict[str, Any]:
    if version.strip().lower() == "latest":
        release = http_get_json(f"{GITHUB_API}/repos/{UPSTREAM_REPO}/releases/latest")
    else:
        official = normalize_official_version(version)
        release = http_get_json(
            f"{GITHUB_API}/repos/{UPSTREAM_REPO}/releases/tags/v{official}"
        )
    if not is_stable_release(release):
        raise BuildError(
            f"Release {release.get('tag_name')} is a draft or prerelease; "
            "this project packages stable official releases only"
        )
    tag = str(release.get("tag_name") or "")
    official_version = normalize_official_version(tag)
    assets = {asset["name"]: asset for asset in release.get("assets") or []}
    return {
        "tag": tag,
        "official_version": official_version,
        "html_url": release.get("html_url"),
        "assets": assets,
    }


def asset_sha256(asset: dict[str, Any]) -> str | None:
    digest = str(asset.get("digest") or "")
    if digest.startswith("sha256:"):
        return digest.split(":", 1)[1].lower()
    return None


def current_platform() -> tuple[str, str]:
    system = platform.system().lower()
    machine = platform.machine().lower()
    if machine in {"amd64", "x86_64"}:
        arch = "x86_64"
    elif machine in {"arm64", "aarch64"}:
        arch = "aarch64"
    else:
        raise BuildError(f"Unsupported host architecture: {platform.machine()}")
    if system not in {"linux", "windows"}:
        raise BuildError(
            f"Unsupported host OS {platform.system()}; use Linux or Windows"
        )
    return system, arch


def ensure_innoextract(cache_dir: Path) -> Path:
    system, arch = current_platform()
    key = (system, arch)
    if key not in INNOEXTRACT_ASSETS:
        # Windows ARM runners can still execute the x64 unpacker under emulation,
        # but GitHub windows-latest is x64. Fall back to the Windows x64 binary.
        if system == "windows":
            key = ("windows", "x86_64")
        else:
            raise BuildError(f"No pinned innoextract binary for {system}/{arch}")
    filename, expected_hash = INNOEXTRACT_ASSETS[key]
    destination = cache_dir / f"innoextract-{INNOEXTRACT_VERSION}" / filename
    if destination.is_file() and sha256_file(destination) == expected_hash:
        destination.chmod(destination.stat().st_mode | stat.S_IEXEC)
        return destination
    url = f"{INNOEXTRACT_RELEASE}/{filename}"
    log(f"Downloading innoextract {INNOEXTRACT_VERSION} from {url}")
    download_file(url, destination)
    actual = sha256_file(destination)
    if actual != expected_hash:
        destination.unlink(missing_ok=True)
        raise BuildError(
            f"innoextract hash mismatch: expected {expected_hash}, got {actual}"
        )
    destination.chmod(destination.stat().st_mode | stat.S_IEXEC)
    return destination


def flatten_extracted_tree(extract_dir: Path, payload_dir: Path) -> list[str]:
    if payload_dir.exists():
        shutil.rmtree(payload_dir)
    payload_dir.mkdir(parents=True)
    copied: list[str] = []
    for source in extract_dir.rglob("*"):
        if not source.is_file():
            continue
        relative = source.relative_to(extract_dir)
        parts = relative.parts
        if parts and parts[0] in INSTALL_PREFIXES:
            relative = Path(*parts[1:]) if len(parts) > 1 else Path()
        if not relative.parts:
            continue
        destination = payload_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        copied.append(relative.as_posix())
    return sorted(copied)


def pe_machine(path: Path) -> int:
    with path.open("rb") as handle:
        header = handle.read(64)
        if len(header) < 64 or header[:2] != b"MZ":
            raise BuildError(f"{path} is not a PE executable")
        e_lfanew = struct.unpack_from("<I", header, 0x3C)[0]
        handle.seek(e_lfanew)
        signature = handle.read(6)
        if len(signature) < 6 or signature[:4] != b"PE\0\0":
            raise BuildError(f"{path} has an invalid PE header")
        return struct.unpack_from("<H", signature, 4)[0]


def validate_payload(payload_dir: Path, arch: str) -> None:
    missing = [
        relative
        for relative in REQUIRED_FILES[arch]
        if not (payload_dir / relative).is_file()
    ]
    if missing:
        raise BuildError(
            "Extracted payload is missing required files: " + ", ".join(missing)
        )
    expected_machine = PE_MACHINES[arch]
    for relative in ("Zed.exe", "bin/zed.exe"):
        machine = pe_machine(payload_dir / relative)
        if machine != expected_machine:
            raise BuildError(
                f"{relative} architecture mismatch: expected {arch} "
                f"(PE machine 0x{expected_machine:04x}), got 0x{machine:04x}"
            )


def copy_portable_overlay(payload_dir: Path, official_version: str, portable: str) -> None:
    overlay = REPO_ROOT / "portable"
    for source in overlay.rglob("*"):
        if not source.is_file():
            continue
        relative = source.relative_to(overlay)
        destination = payload_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    version_text = (
        f"portable_version={portable}\n"
        f"official_version={official_version}\n"
        f"upstream=https://github.com/{UPSTREAM_REPO}/releases/tag/v{official_version}\n"
    )
    (payload_dir / "VERSION.txt").write_text(version_text, encoding="utf-8")
    for license_name in ("LICENSE", "LICENSE-GPL", "LICENSE-APACHE"):
        source = REPO_ROOT / license_name
        if not source.is_file():
            raise BuildError(f"Missing license file: {source}")
        shutil.copy2(source, payload_dir / license_name)


def make_zip(payload_dir: Path, zip_path: Path, root_name: str) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for source in sorted(payload_dir.rglob("*")):
            if not source.is_file():
                continue
            relative = source.relative_to(payload_dir).as_posix()
            archive.write(source, f"{root_name}/{relative}")


def extract_installer(innoextract: Path, installer: Path, extract_dir: Path) -> None:
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    extract_dir.mkdir(parents=True)
    command = [
        str(innoextract),
        "--extract",
        "--output-dir",
        str(extract_dir),
        str(installer),
    ]
    log("Extracting installer: " + " ".join(command))
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        raise BuildError(
            "innoextract failed:\n"
            + (completed.stdout or "")
            + (completed.stderr or "")
        )


def build_arch(
    *,
    release: dict[str, Any],
    arch: str,
    portable: str,
    out_dir: Path,
    cache_dir: Path,
    keep_work: bool,
) -> Path:
    asset_name = ARCH_ASSETS[arch]
    asset = release["assets"].get(asset_name)
    if not asset:
        raise BuildError(
            f"Release {release['tag']} does not include Windows asset {asset_name}"
        )
    download_url = asset["browser_download_url"]
    expected_digest = asset_sha256(asset)
    installer_path = cache_dir / "installers" / release["official_version"] / asset_name
    if not installer_path.is_file() or (
        expected_digest and sha256_file(installer_path) != expected_digest
    ):
        log(f"Downloading {download_url}")
        download_file(download_url, installer_path)
    actual_digest = sha256_file(installer_path)
    if expected_digest and actual_digest != expected_digest:
        installer_path.unlink(missing_ok=True)
        raise BuildError(
            f"{asset_name} hash mismatch: expected {expected_digest}, got {actual_digest}"
        )
    log(f"Verified {asset_name} sha256={actual_digest}")

    innoextract = ensure_innoextract(cache_dir)
    work_dir = Path(
        tempfile.mkdtemp(prefix=f"zed-portable-{arch}-", dir=cache_dir / "work")
    )
    try:
        extract_dir = work_dir / "extracted"
        payload_dir = work_dir / "payload"
        extract_installer(innoextract, installer_path, extract_dir)
        copied = flatten_extracted_tree(extract_dir, payload_dir)
        log(f"Flattened {len(copied)} files into the portable tree")
        validate_payload(payload_dir, arch)
        copy_portable_overlay(payload_dir, release["official_version"], portable)
        root_name = f"zed-portable-{portable}-windows-{arch}"
        zip_path = out_dir / f"{root_name}.zip"
        make_zip(payload_dir, zip_path, root_name)
        checksum_path = out_dir / f"{root_name}.zip.sha256"
        checksum_path.write_text(
            f"{sha256_file(zip_path)}  {zip_path.name}\n", encoding="utf-8"
        )
        log(f"Wrote {zip_path}")
        return zip_path
    finally:
        if not keep_work:
            shutil.rmtree(work_dir, ignore_errors=True)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Download an official Zed Windows installer and package a portable tree."
        )
    )
    parser.add_argument(
        "--version",
        default="latest",
        help="Official Zed version such as 1.33.0, or 'latest' (default).",
    )
    parser.add_argument(
        "--arch",
        choices=["x86_64", "aarch64", "all"],
        default="x86_64",
        help="Windows architecture to package (default: x86_64).",
    )
    parser.add_argument(
        "--portable-build",
        type=int,
        default=None,
        help="Extra version digit. Defaults to the integer in portable-build.",
    )
    parser.add_argument(
        "--out",
        default=str(REPO_ROOT / "dist"),
        help="Output directory for zip artifacts.",
    )
    parser.add_argument(
        "--cache",
        default=str(REPO_ROOT / ".cache"),
        help="Cache directory for installers and innoextract.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Resolve the release and print the build plan without downloading.",
    )
    parser.add_argument(
        "--print-portable-version",
        action="store_true",
        help="Print only the portable version for the selected official release.",
    )
    parser.add_argument(
        "--print-official-version",
        action="store_true",
        help="Print only the official stable version for the selected release.",
    )
    parser.add_argument(
        "--covers-official",
        metavar="OFFICIAL_VERSION",
        help=(
            "Read portable release tags from stdin and print true if any tag "
            "already covers OFFICIAL_VERSION, otherwise false."
        ),
    )
    parser.add_argument(
        "--keep-work",
        action="store_true",
        help="Keep temporary extraction directories.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        portable_build = (
            args.portable_build
            if args.portable_build is not None
            else read_default_portable_build()
        )
        if args.covers_official:
            tags = [line.strip() for line in sys.stdin if line.strip()]
            covered = any_portable_release_covers_official(tags, args.covers_official)
            print("true" if covered else "false")
            return 0
        release = resolve_release(args.version)
        portable = portable_version(release["official_version"], portable_build)
        arches = ["x86_64", "aarch64"] if args.arch == "all" else [args.arch]
        plan = {
            "upstream_release": release["html_url"],
            "official_version": release["official_version"],
            "portable_build": portable_build,
            "portable_version": portable,
            "architectures": arches,
            "assets": {
                arch: {
                    "name": ARCH_ASSETS[arch],
                    "url": (release["assets"].get(ARCH_ASSETS[arch]) or {}).get(
                        "browser_download_url"
                    ),
                    "sha256": asset_sha256(release["assets"].get(ARCH_ASSETS[arch]) or {}),
                }
                for arch in arches
            },
        }
        if args.print_official_version:
            print(release["official_version"])
            return 0
        if args.print_portable_version:
            print(portable)
            return 0
        log(json.dumps(plan, indent=2))
        if args.dry_run:
            missing = [
                ARCH_ASSETS[arch]
                for arch in arches
                if ARCH_ASSETS[arch] not in release["assets"]
            ]
            if missing:
                raise BuildError(
                    "Release is missing Windows assets: " + ", ".join(missing)
                )
            log("Dry run complete.")
            return 0

        cache_dir = Path(args.cache)
        (cache_dir / "work").mkdir(parents=True, exist_ok=True)
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        for arch in arches:
            build_arch(
                release=release,
                arch=arch,
                portable=portable,
                out_dir=out_dir,
                cache_dir=cache_dir,
                keep_work=args.keep_work,
            )
        return 0
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
