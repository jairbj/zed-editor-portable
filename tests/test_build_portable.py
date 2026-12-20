#!/usr/bin/env python3
"""Unit tests for portable versioning and payload layout helpers."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_portable  # noqa: E402


class VersionTests(unittest.TestCase):
    def test_official_version_becomes_four_part_portable_version(self) -> None:
        self.assertEqual(build_portable.portable_version("1.33.0", 0), "1.33.0.0")
        self.assertEqual(build_portable.portable_version("v1.33.0", 0), "1.33.0.0")

    def test_portable_build_digit_can_increment(self) -> None:
        self.assertEqual(build_portable.portable_version("1.33.0", 1), "1.33.0.1")
        self.assertEqual(build_portable.portable_version("1.33.0", 12), "1.33.0.12")

    def test_rejects_invalid_official_versions(self) -> None:
        with self.assertRaises(build_portable.BuildError):
            build_portable.normalize_official_version("1.33")
        with self.assertRaises(build_portable.BuildError):
            build_portable.normalize_official_version("latest")
        with self.assertRaises(build_portable.BuildError):
            build_portable.normalize_official_version("1.33.0-pre")
        with self.assertRaises(build_portable.BuildError):
            build_portable.normalize_official_version("nightly")

    def test_stable_release_rejects_drafts_and_prereleases(self) -> None:
        self.assertTrue(
            build_portable.is_stable_release({"draft": False, "prerelease": False})
        )
        self.assertFalse(
            build_portable.is_stable_release({"draft": True, "prerelease": False})
        )
        self.assertFalse(
            build_portable.is_stable_release({"draft": False, "prerelease": True})
        )

    def test_portable_release_covers_official_version(self) -> None:
        self.assertTrue(
            build_portable.portable_release_covers_official("1.33.0.0", "1.33.0")
        )
        self.assertTrue(
            build_portable.portable_release_covers_official("1.33.0.1", "v1.33.0")
        )
        self.assertFalse(
            build_portable.portable_release_covers_official("1.33.1.0", "1.33.0")
        )
        self.assertFalse(
            build_portable.portable_release_covers_official("1.33.0", "1.33.0")
        )
        self.assertTrue(
            build_portable.any_portable_release_covers_official(
                ["1.32.2.0", "1.33.0.0"], "1.33.0"
            )
        )
        self.assertFalse(
            build_portable.any_portable_release_covers_official(
                ["1.32.2.0"], "1.33.0"
            )
        )

    def test_default_portable_build_file_is_zero(self) -> None:
        self.assertEqual(build_portable.read_default_portable_build(ROOT), 0)

    def test_print_portable_version_flag_is_accepted(self) -> None:
        args = build_portable.parse_args(
            ["--version", "1.33.0", "--print-portable-version"]
        )
        self.assertTrue(args.print_portable_version)
        self.assertEqual(args.version, "1.33.0")

    def test_print_official_version_and_covers_official_flags_are_accepted(self) -> None:
        official_args = build_portable.parse_args(
            ["--version", "latest", "--print-official-version"]
        )
        self.assertTrue(official_args.print_official_version)
        covers_args = build_portable.parse_args(["--covers-official", "1.33.0"])
        self.assertEqual(covers_args.covers_official, "1.33.0")


class LayoutTests(unittest.TestCase):
    def test_flatten_merges_inno_install_prefixes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            extract_dir = Path(tmp) / "extracted"
            payload_dir = Path(tmp) / "payload"
            (extract_dir / "code$GetInstallDir" / "bin").mkdir(parents=True)
            (extract_dir / "app" / "tools").mkdir(parents=True)
            (extract_dir / "code$GetInstallDir" / "Zed.exe").write_bytes(b"zed")
            (extract_dir / "code$GetInstallDir" / "bin" / "zed.exe").write_bytes(b"cli")
            (extract_dir / "app" / "tools" / "auto_update_helper.exe").write_bytes(b"upd")

            copied = build_portable.flatten_extracted_tree(extract_dir, payload_dir)

            self.assertEqual(
                copied,
                ["Zed.exe", "bin/zed.exe", "tools/auto_update_helper.exe"],
            )
            self.assertTrue((payload_dir / "Zed.exe").is_file())
            self.assertTrue((payload_dir / "bin" / "zed.exe").is_file())
            self.assertTrue((payload_dir / "tools" / "auto_update_helper.exe").is_file())


class LicenseAndOverlayTests(unittest.TestCase):
    def test_repository_keeps_zed_license_files(self) -> None:
        gpl = (ROOT / "LICENSE-GPL").read_text(encoding="utf-8")
        apache = (ROOT / "LICENSE-APACHE").read_text(encoding="utf-8")
        license_notice = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", gpl)
        self.assertIn("Copyright 2022 - 2025 Zed Industries, Inc.", apache)
        self.assertIn("GPL-3.0-or-later", license_notice)
        self.assertIn("LICENSE-GPL", license_notice)
        self.assertIn("LICENSE-APACHE", license_notice)

    def test_portable_overlay_includes_license_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload_dir = Path(tmp) / "payload"
            payload_dir.mkdir()
            build_portable.copy_portable_overlay(payload_dir, "1.33.0", "1.33.0.0")
            for name in ("LICENSE", "LICENSE-GPL", "LICENSE-APACHE", "NOTICE.txt"):
                self.assertTrue((payload_dir / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
