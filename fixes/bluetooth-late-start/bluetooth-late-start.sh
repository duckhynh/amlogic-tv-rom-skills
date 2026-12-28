#!/system/bin/sh
# Bluetooth gives up after six crashes, which happens when it starts before the
# Wi-Fi/Bluetooth chip is up. Turn it on again once, if the user wants it on.
# Kernel module of the Wi-Fi/Bluetooth chip. Find yours with: adb shell lsmod
MODULE=vlsicomm
off=0
for i in $(seq 40); do
    sleep 5
    [ "$(settings get global bluetooth_on)" = 1 ] || exit 0
    case "$(dumpsys bluetooth_manager | grep -m1 '^ *state:')" in
        *BLE*|*TURNING*) off=0 ;;
        *OFF*) off=$((off + 1)) ;;
        *ON*) exit 0 ;;
    esac
    if [ $off -ge 3 ] && grep -q "^$MODULE " /proc/modules; then
        log -t bluetooth-late-start "Bluetooth is off but should be on, enabling it"
        cmd bluetooth_manager enable
        exit 0
    fi
done
