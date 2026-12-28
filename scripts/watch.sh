#!/bin/bash
# watch.sh <name> [--once]: show build progress; Ctrl+C leaves the build running
case "${1:-}" in ''|-h|--help) sed -n '2s/^# //p' "$0"; exit 0;; esac
out=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/build; n=$1
while :; do
  if systemctl --user is-active -q "rom-$n"; then t="RUNNING"
  elif [ -f "$out/$n.status" ]; then t="FINISHED, $(cat "$out/$n.status") (rc=0 means success)"
  elif [ -f "$out/$n.log" ]; then t="INTERRUPTED, run build.sh again to continue"
  else t="NO SUCH BUILD"; fi
  [ "${2:-}" = --once ] || clear
  echo "BUILD $n: $t   ($(date +%T))"
  free -h | awk 'NR==2{print "RAM free: "$7" / "$2} NR==3{print "Swap used: "$3" / "$2}'
  tail -n 1 "$out/$n.guard.log" 2>/dev/null; tail -n 6 "$out/$n.log" 2>/dev/null | cut -c1-150
  [ "${2:-}" = --once ] && exit; sleep 3
done
