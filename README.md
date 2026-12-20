# Zed Editor Portable

[Leia em português do Brasil](README.pt-BR.md)

This project publishes a **portable Windows copy of [Zed](https://zed.dev/)**. You download a zip, extract it, and run the editor. There is no installer.

It is **unofficial**. It is not made or supported by Zed Industries. The zip contains the official Zed Windows programs, plus a few launcher files so settings can stay next to the editor.

## Download

1. Open the [latest release](https://github.com/jairbj/zed-editor-portable/releases/latest).
2. Download the zip that matches your PC:
   - Most Windows computers: `zed-portable-…-windows-x86_64.zip`
   - Windows on ARM: `zed-portable-…-windows-aarch64.zip`
3. If you want to check the download, each zip has a matching `.sha256` file on the same release page.

To see whether Windows is x64 or ARM, open **Settings → System → About** and look at **System type**.

## Extract and run

1. Extract the zip to a folder you can write to, such as `C:\Apps\Zed` or a USB drive. Avoid `Program Files`.
2. Open that folder and double-click `zed-portable.cmd`.
3. If you want the `zed` command line, use `zed-cli.cmd`.

Use those launchers. They keep settings, extensions, and logs in the `data` folder beside the editor. Opening `Zed.exe` directly uses Zed’s normal Windows user folders instead.

Automatic updates are turned off in the included settings, so Zed does not replace this portable copy with a regular installation. To move to a newer version, download a newer zip and extract it. You can copy your old `data` folder into the new folder if you want to keep your settings.

## Version numbers

A portable version is the official Zed version plus one extra number.

| Official Zed | First portable release | Later portable rebuild of the same Zed version |
| --- | --- | --- |
| `1.33.0` | `1.33.0.0` | `1.33.0.1` |

So `1.33.0.0` means official Zed `1.33.0`, first portable package of that version.

## License

Zed itself is free software. Most of it is under the GNU General Public License version 3 or later. Some parts are under the Apache License 2.0. The copyright notice on the Apache-licensed files is **Copyright 2022 - 2025 Zed Industries, Inc.**

The zip includes `LICENSE`, `LICENSE-GPL`, `LICENSE-APACHE`, and `NOTICE.txt`. You can use, study, share, and change Zed under those licenses. This portable packaging is unofficial and is not affiliated with Zed Industries.

Developers who want to rebuild or republish packages can read [DEVELOPING.md](DEVELOPING.md).
