---
name: fix-problems
description: Use when a ROM or GSI on a TV box misbehaves - bootloop, stuck on logo, Wi-Fi, Bluetooth dropping, stuttering video, YouTube not playing, wrong LED clock, HDMI-CEC - or when an AOSP build fails.
---

# Fix problems

Find the cause first, fix later. Change one thing at a time.

## 1. Save the evidence

The moment the problem is happening is the most valuable one. **Before** closing the app, rebooting or pressing anything:

```bash
d=boxes/<name>/problem-$(date +%m%d-%H%M); mkdir -p "$d"
adb -s <box> exec-out screencap -p > "$d/screen.png"
adb -s <box> logcat -d -b all -v time > "$d/logcat.txt"
adb -s <box> shell 'uptime; dmesg' > "$d/dmesg.txt"
adb -s <box> bugreport "$d/bugreport.zip"
```

Logs can contain accounts and Wi-Fi names: keep them in `boxes/`, never send them away. Ask what the user was doing and whether it happens every time.

## 2. Look it up

Search for the symptom in `docs/troubleshooting.md`. The same symptom is not yet the same cause: run the "Check" line on this box before using the fix. How to build a fix in: `fixes/README.md`.

## 3. Prove it, then fix it

1. State one hypothesis and its evidence.
2. Try the smallest change: `setprop`, a temporary mount (`mount --bind`), or installing an app over the old one. Most of these disappear after a reboot and need no build. Ask before changing anything on the box.
3. When the problem is gone, **bring it back** to be sure this was the cause.
4. Put the fix in the source, build, test on the box again.

After three failed attempts: stop and question the first hypothesis.

## 4. No picture

Flash the rescue file so the box is usable, then analyse. Without ADB a UART cable is needed. Common causes: wrong GSI type, wrong VNDK, AVB still on.

## 5. Write it down

Add new problems to the progress file of the box: symptom, evidence, fix, how it was checked. If the cause is unknown, write "unknown".
