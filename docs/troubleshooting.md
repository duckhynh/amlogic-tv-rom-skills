**English** | [Tiếng Việt](troubleshooting.vi.md)

# Fixes by symptom

Find what you see, **check that your box really has it**, try the fix, and only then build it in. These come from real work on an Amlogic box with Android 11 drivers and Android 16; a different box can show the same symptom for another reason. Nothing here is applied automatically.

`setprop` lines need `adb root` first. A value starting with `ro.` cannot be tried on a running box: add it to `system.prop` in the build configuration.

## Speed and picture

**Apps open very slowly, about 3 seconds per app**
- Check: `adb shell logcat -d | grep -i lmkd` shows it exiting and restarting.
- Cause: old drivers ask for memory handling that Android 16 no longer has.
- Keep: `ro.lmk.use_new_strategy=true`

**The interface feels like 30 fps**
- Check: `adb shell dumpsys SurfaceFlinger --latency` shows new frames at every second refresh only.
- Try: `adb shell setprop debug.sf.enable_gl_backpressure 0`, then `adb shell stop` and `adb shell start`.
- Keep: `debug.sf.enable_gl_backpressure=0`

**Video stutters although the app drops no frames**
- Check: the app reports no dropped frames, but fewer frames reach the screen than it sends.
- Try: `adb shell setprop persist.sys.phh.enable_sf_hwc_backpressure false`, then `stop` and `start`. Where this was the cause it went from 18 to 57 fps.
- Keep: `persist.sys.phh.enable_sf_hwc_backpressure=false`

**YouTube says "This video format is not supported"**
- Check: it happens while signed out.
- Cause: every format of that video needs a DRM key and the box has no secure decoder. It played after signing in. There is no bypass, and none should be sought.

## Bluetooth

**The speaker disconnects when music is paused, or Bluetooth crashes when turned on**
- Check: the chip is an Amlogic W1 (`adb shell lsmod` lists `vlsicomm`), and the Bluetooth log ends with `HCI_Enhanced_Flush` unanswered, or `hci_layer` aborts on an unexpected event.
- Keep: `fixes/amlogic-w1-bluetooth.patch`. Control test: 30 of 30 passes with it; the fault returned in the first round without it. Other chips do not need it.

**Bluetooth is off after the first boot**
- Check: turning it on by hand works, and the log shows it crashing before the Wi-Fi/Bluetooth module is loaded.
- Keep: `fixes/bluetooth-late-start/`, with the module name of your chip filled in.

**A speaker often fails to connect at the first try**
- Try: `adb shell setprop bluetooth.core.classic.page_timeout 16384`, then turn Bluetooth off and on. This waits about 10 seconds instead of 5.
- Keep: `bluetooth.core.classic.page_timeout=16384`

## Clock, sleep and remote

**The LED clock on the front is some hours off**
- Check: the difference equals your time zone, while the time on the TV is right.
- Cause: the LED driver uses the time zone of the kernel, which Android 16 no longer sets.
- Keep: `fixes/kernel-timezone/`

**The box wakes by itself, its light blinks, or Ethernet drops while asleep**
- Check: `adb shell dmesg | grep -i suspend` shows it going to sleep and waking again and again.
- Try: `adb shell 'echo tv_no_suspend > /sys/power/wake_lock'`; it is gone after a reboot.
- Keep: `fixes/no-kernel-suspend.rc`. The box stays slightly warmer.

**Turning on the TV does not wake the box**
- Check: HDMI-CEC is on in the TV and the box, and `adb shell dumpsys hdmi_control` lists a routing change.
- Keep: `ro.hdmi.cec.source.playback_device_action_on_routing_control=wake_up_and_send_active_source`

**Back on the home screen does not return to the top**
- Try: `adb shell setprop persist.wm.debug.predictive_back 0`, then reboot.
- Keep: `persist.wm.debug.predictive_back=0`

## While building

| Symptom | Cause and fix |
|---|---|
| Computer freezes at `Running globs` | This step uses a lot of RAM. Turn on enough swap and use `scripts/build.sh` |
| Computer freezes when building and packing at once | The disk is congested even with RAM free. Do one thing at a time. `packrom.py` refuses to run during a build |
| System apps fail after flashing a ROM signed with other keys | When keys change, the data must be erased while flashing |

## Not covered yet

Switching to 24/25 Hz for films, 4K TVs, HDR.
