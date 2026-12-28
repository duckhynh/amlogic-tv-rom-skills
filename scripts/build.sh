#!/bin/bash
# build.sh <name> <lunch> <target...>
# Build AOSP in the background with RAM/CPU limits. Log and result: build/<name>.log, build/<name>.status
# Source directory: AOSP_DIR, default build/aosp
set -u
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); root=$(dirname "$here"); out=$root/build
if [ "${1:-}" = --run ]; then
  shift; name=$1 src=$2 jobs=$3 lunch_name=$4; shift 4
  cd "$src" || { rm -f "${out:?}/build-running"; echo "rc=1" > "$out/$name.status"; exit 1; }
  ( set +u; source build/envsetup.sh && lunch "$lunch_name" && m "-j$jobs" "$@" ) > "$out/$name.log" 2>&1
  rc=$?; rm -f "${out:?}/build-running"; echo "rc=$rc" > "$out/$name.status"; exit $rc
fi
case "${1:-}" in ''|-h|--help) sed -n '2,4s/^# //p' "$0"; exit 0;; esac
[ $# -ge 3 ] || { echo "Usage: build.sh <name> <lunch> <target...>"; exit 2; }
name=$1; shift
[[ $name =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]] || { echo "Names may only use letters, digits, - and _."; exit 2; }
src=$(realpath -m "${AOSP_DIR:-$out/aosp}")
[ -f "$src/build/envsetup.sh" ] || { echo "No AOSP source in $src"; exit 1; }
[ -n "${SKIP_SWAP_CHECK:-}" ] || [ -n "$(swapon --show --noheadings)" ] || { echo "Swap is off. Building without swap can easily freeze the computer."; exit 1; }
python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import packrom; sys.exit(packrom.building())' "$here" || { echo "Another build is already running."; exit 1; }
pgrep -x 'chrome|firefox' >/dev/null && echo "Close the browser while building to leave RAM free."
read -r mem cpu jobs < <(python3 "$here/hostcheck.py" limits) || exit 1
mkdir -p "$out"; rm -f "${out:?}/${name:?}.status"
unit=rom-$name.service
echo "$(cat /proc/sys/kernel/random/boot_id) $unit" > "$out/build-running"
systemd-run --user --quiet --collect --unit="$unit" -p "MemoryHigh=${mem}G" -p "CPUQuota=$cpu%" -p CPUWeight=20 -p Nice=15 \
  -p IOWeight=20 -p IOSchedulingClass=idle -p OOMScoreAdjust=800 --setenv=LANG=C.UTF-8 \
  /bin/bash "$here/build.sh" --run "$name" "$src" "$jobs" "$@" || { rm -f "${out:?}/build-running"; exit 1; }
systemd-run --user --quiet --collect --unit="rom-canh-$name" /bin/bash -c 'exec python3 "$1" "$2" > "$3" 2>&1' _ \
  "$here/ramguard.py" "$unit" "$out/$name.guard.log" || echo "The RAM guard could not start; the build continues without it."
echo "Started build $name: at most $mem GB RAM, $jobs jobs. Watch: scripts/watch.sh $name"
