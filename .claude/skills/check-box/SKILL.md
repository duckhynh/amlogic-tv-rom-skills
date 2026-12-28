---
name: check-box
description: Use when finding out whether a TV box can take a ROM or GSI, reading chip, Treble, VNDK or 32/64-bit over ADB, choosing the GSI type (arm64, arm32_binder64), or comparing a box with a rescue .img.
---

# Check the box

## Read the details (read only, changes nothing on the box)

1. On the box: Settings > About, press Build number 7 times, then turn on USB debugging or network debugging in Developer options.
2. `adb connect <box IP>:5555`, look at the TV and allow it.
3. `python3 scripts/boxinfo.py --name <name> --serial <box IP>:5555`
4. Read the printed model to the user and have them confirm it. If it is not the box, delete the new `box.json` and start over: it is easy to read a phone that is plugged in.

`null` means it could not be read. Never fill it in yourself. `dt_id` is the board design. A different `dt_id` is certainly the wrong file. The same `dt_id` is **not proof of the right one**: many brands share a design, so also compare the box name and the text printed on the board.

If ADB does not connect, help the user turn it on again. Do not guess details from the box name.

## Rule out early (as soon as box.json exists)

`python3 scripts/compat.py boxes/<name>/box.json`

- `DO NOT PROCEED`: **stop now** and say why. Do not send the user looking for firmware or buying cables.
- `... THE RESCUE .IMG IS MISSING`: go to `rescue-file`.

## Verdict (once there is a rescue file)

`python3 scripts/compat.py boxes/<name>/box.json <rescue.img>`

| Result | What to do |
|---|---|
| `OK TO TRY` | Have the user confirm the file is for this exact box name and version. Only then go to `try-gsi`. Say clearly: good enough to try, no promise that Wi-Fi or Bluetooth work |
| `UNSURE` | Explain each reason; the user decides |
| `DO NOT PROCEED` | Stop. Say why and what is missing |

Two common reasons with stock firmware that this kit **cannot handle yet**: `system` is too small or stored in several extents (`super` would have to be repartitioned), and AVB is on. The tool refuses to pack either. Look for another `.img` that is known to work on the same board, or stop.
