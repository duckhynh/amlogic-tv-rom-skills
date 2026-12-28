---
name: pack-and-flash
description: Use when there is a system.img to pack into an .img for Amlogic USB Burning Tool, when checking a file before flashing, when flashing a ROM to a box, or when the flashing tool reports an error.
---

# Pack and flash

First: rescue file `PASS`, flashing mode tried, `compat.py` prints `OK TO TRY` or the user accepted every `UNSURE` point, and `system.img` is the GSI type of the box. If anything is missing go back to `build-rom`, even when the user already has a `system.img`.

## Pack

```bash
python3 scripts/packrom.py pack <rescue.img> <system.img> boxes/<name>/<rom>.img --box boxes/<name>/box.json
```

Only `system` is replaced; bootloader, kernel and drivers stay those of the rescue file. To change the logo or boot add `--replace logo=<file>`. The command checks compatibility again, checks both inputs, then compares the output. Add `--accept-risks` only after the user has said yes to every `UNSURE` point.

Only flash a file that got `PASS`. On `FAIL` or `ERROR` stop and read the reason; never edit anything by hand to get past a check. Write the sha256 in the progress file.

The tool **does not detect** a 32-bit system on a 64-bit box or the reverse. Compare the file with `GSI type needed` yourself. A wrong one hangs on the logo and the rescue file must be flashed.

## Copy to Windows

Use a simple directory such as `C:\rom\`. Compare the hash on Windows: `certutil -hashfile C:\rom\<rom>.img SHA256`. If it differs, copy again.

## Flash

Say one sentence again: the data on the box will be lost, and flashing the rescue file brings the old system back.

1. Open USB Burning Tool and choose the ROM file.
2. Turn on `Erase Flash` and choose `Normal Erase`. Not `Erase All(INCL UnifyKey)`, and leave `Erase Key` off.
3. Put the box in flashing mode as written in the progress file, press Start.
4. Wait for 100%, press Stop, unplug the cable, connect power. The first boot can take several minutes.

If it breaks off: do not pull the power at once; press Stop and flash again from the start. If the mode cannot be reached any more, use `rescue-file`. Flashing from Linux is not supported by this kit.

## After flashing

The user looks at the TV and confirms: picture, sound, remote, Wi-Fi, Ethernet, Bluetooth, video, sleep and wake. Anything not tried goes under "Not verified". Until all are checked, do not call the ROM stable. Offer to help write a box report (`.github/ISSUE_TEMPLATE/box-report.yml`) so owners of the same box can benefit; the user posts it.
