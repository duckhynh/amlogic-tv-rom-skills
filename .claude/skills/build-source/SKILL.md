---
name: build-source
description: Use when downloading the AOSP and TrebleDroid source, creating the Android TV configuration for a box, building systemimage, checking whether a computer is strong enough to build Android, or when a Linux computer freezes or runs out of memory (OOM) while building.
---

# Build from source

First: the box showed a picture with the prebuilt ROM, and `python3 scripts/hostcheck.py 2` prints `READY`. The minimum and recommended computer are in `README.md`.

## Versions that have been built

`android-16.0.0_r2` + TrebleDroid branch `android-16.0` + `device/google/atv` (part of AOSP), release code `bp2a`. On 2026-12-29 TrebleDroid already had an `android-17.0` branch; this kit has not tried it. For another version, take the matching pair from `build.sh` in https://github.com/TrebleDroid/treble_experimentations; never combine versions yourself.

## Download (over 100 GB on disk, many hours)

Needs Google's `repo`: https://source.android.com/docs/setup/download

```bash
mkdir -p build/aosp && cd build/aosp
repo init -u https://android.googlesource.com/platform/manifest -b android-16.0.0_r2 --depth=1
git clone https://github.com/TrebleDroid/treble_manifest .repo/local_manifests -b android-16.0
repo sync -c -j4 --no-tags
```

If the connection drops, run `repo sync` again; it continues.

## Create the configuration

`python3 scripts/newdevice.py <name> bp2a build/aosp` prints the build command. The configuration follows the box: 32 or 64-bit, VNDK and name come from `box.json`. Tell the user before starting: the 32-bit template is trimmed from one that ran on a real box, the `arm64` one has only been checked to load in the build system, and neither has been built completely in this form. The first entry of `PRODUCT_LOCALES` in the new `.mk` file is the default language; ask the user which one they want.

Build without any fix first. Take one from `fixes/` only when its check in `docs/troubleshooting.md` matches this box.

## Build

`bash scripts/build.sh <name> <lunch> systemimage`, watch it with `bash scripts/watch.sh <name>`.

- The script limits RAM and CPU and pauses when memory is nearly used up. Do not run `m` directly.
- `Running globs` or `analyzing` shows no percentage and can sit there for 15–20 minutes. That is normal.
- Close the browser. Do not pack or copy large files meanwhile.
- `rc=0` is success. Otherwise find the **first** `error:` or `FAILED` in `build/<name>.log`.
- If the computer froze and was restarted: run the same command again; finished work is kept.

Output: `build/aosp/out/target/product/<name with _ instead of ->_tv/system.img`, for example `my_box_tv`. If it is larger than the room for system, remove apps and languages; do not cut at random.

## Signing keys

By default AOSP signs with public keys: fine only for your own use. A ROM for other people needs its own keys, kept outside the repo with a backup. After changing keys the box must be wiped when flashing.
