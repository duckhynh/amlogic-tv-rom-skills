---
name: rescue-file
description: Use when looking for or checking a stock .img firmware for an Amlogic box, when a box is stuck on the logo, dead, bootlooping or bricked and must be reflashed with USB Burning Tool, or when asked whether a backup is needed.
---

# The rescue file

The rescue `.img` does two jobs: it brings the box back when something breaks, and it is the base the new ROM is packed into. With the right file **no partition backup is needed**. A partition backup does not replace this file.

**No `.img` for this exact box: stop here**, even if the user accepts the risk or already has a backup.

## Find it

Give the user three things to search with: the box name, and `dt_id` and `soc` from `box.json`. In this order:

1. The support page of the maker or seller.
2. Another ROM known to run on the same board (for example SlimBOX TV).
3. Forums: only a source the user picks. Say clearly that the file comes from a stranger.

It must be a USB Burning Tool package. An OTA `.zip` with `payload.bin` does not work.

## Check it

```bash
python3 scripts/amlpkg.py verify <file.img>
python3 scripts/compat.py boxes/<name>/box.json <file.img>
```

`PASS` only means the file is intact. If the chip or board is wrong, **do not flash it**, even when the box name is identical.

## Learn to enter flashing mode before you need it

Needed: a Windows computer with Amlogic USB Burning Tool and a USB cable with type A on both ends. The method differs per box; usually hold the reset button (often inside the AV hole or underneath), plug in the USB cable, then connect power. The user tries until the tool shows that it sees the device, **without pressing Start**. Write the USB port and the method in the progress file.

If this mode cannot be reached, there is no way back yet: stop.

## Flash the rescue file

In the tool: choose the file, turn on `Erase Flash` with `Normal Erase`. Do not choose `Erase All(INCL UnifyKey)` and do not turn on `Erase Key`. Press Start, wait for 100%, press Stop, and only then unplug the cable.
