---
name: try-gsi
description: Use when an Amlogic box has passed the compatibility check and a prebuilt Android GSI (TrebleDroid, phh) should be tried to see whether it boots, before downloading the AOSP source.
---

# Try a prebuilt ROM

The only goal: find out whether the drivers of the box run with a new Android. This ROM has a phone interface; it is not for daily use.

First: rescue file `PASS`, flashing mode tried, and `compat.py` is not `DO NOT PROCEED`.

## Choose the file

Get it from https://github.com/TrebleDroid/treble_experimentations/releases and check what is newest today. The `GSI type needed` line of `compat.py` decides:

| Type | File |
|---|---|
| `arm32_binder64` | `system-td-arm32_binder64-vanilla.img.xz` |
| `arm64` | `system-td-arm64-vanilla.img.xz` |
| `arm32` | TrebleDroid has none. Stop |

For VNDK 28 or 29 use the `-old` file. On 2026-12-29 the newest was `ci-20250617` (Android 16); the arm32_binder64 download is 554 MiB.

Google also publishes official GSIs, but only for arm64 and x86_64.

## Do it

1. Name the source and size, wait for a yes, download into `boxes/<name>/`, then `unxz -k <file>`.
2. `python3 scripts/packrom.py pack <rescue.img> <system.img> boxes/<name>/try-gsi.img --box boxes/<name>/box.json`. If it reports too little room, stop.
3. Flash it with the `pack-and-flash` skill.
4. Allow up to 10 minutes for the first boot.

## Ask what the user sees

Picture? Remote? Wi-Fi? Bluetooth? Sound? Write each one down; what was not tried is "not tried".

- **Picture:** go to `build-source`. Wi-Fi or sound problems can be fixed later.
- **No picture:** flash the rescue file first, then `fix-problems`. Do not build your own ROM hoping it will fix itself.
