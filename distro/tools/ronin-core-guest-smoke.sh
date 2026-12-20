#!/bin/sh
exec >/dev/ttyS0 2>&1
echo "RONIN_ACPI_MODULE_DIAGNOSTICS"
grep -E '^(button|evdev) ' /proc/modules || true
ls -l /dev/input/event* 2>/dev/null || echo "RONIN_ACPI_INPUT_MISSING"
echo "RONIN_INPUT_DEVICES_BEGIN"
cat /proc/bus/input/devices 2>&1 || true
echo "RONIN_INPUT_SYSFS_BEGIN"
for event in /sys/class/input/event*; do
  [ -e "$event" ] || continue
  printf 'INPUT_EVENT=%s NAME=' "$event"
  cat "$event/device/name" 2>/dev/null || true
  readlink -f "$event/device" 2>/dev/null || true
done
echo "RONIN_ACPI_DEVICES_BEGIN"
for device in /sys/bus/acpi/devices/*; do
  [ -e "$device" ] || continue
  case "$(basename "$device")" in PNP0C0C*|PNP0C0E*) echo "$device"; cat "$device/status" 2>/dev/null || true;; esac
done
echo "RONIN_ACPID_DIAGNOSTICS"
POWER_EVENT="$(for event in /sys/class/input/event*; do [ -e "$event" ] || continue; [ "$(cat "$event/device/name" 2>/dev/null)" = "Power Button" ] && basename "$event"; done)"
if [ -n "$POWER_EVENT" ]; then
  echo "RONIN_EVTEST_DEVICE=/dev/input/$POWER_EVENT"
  evtest "/dev/input/$POWER_EVENT" >/dev/ttyS0 2>&1 &
else
  echo "RONIN_EVTEST_DEVICE_MISSING"
fi
ACPID_PID="$(pidof acpid 2>/dev/null || true)"
echo "ACPID_PID=$ACPID_PID"
if [ -n "$ACPID_PID" ]; then
  for fd in /proc/$ACPID_PID/fd/*; do
    printf 'ACPID_FD '
    readlink "$fd" || true
  done
fi
# BusyBox acpid logs the action it dispatches here. Mirror new log lines to
# serial so the smoke test can distinguish an absent evdev event from a bad handler.
touch /var/log/acpid.log
tail -n 0 -f /var/log/acpid.log >/dev/ttyS0 2>&1 &
if ! grep -q 'Power Button' /proc/bus/input/devices; then
  echo "RONIN_ACPI_BUTTON_MISSING"
  exit 1
fi
if ! VERSION="$(/usr/bin/ronin-core --version 2>&1)"; then
  echo "RONIN_CORE_SMOKE_FAIL"
  exit 1
fi
case "$VERSION" in
  "RONIN "*) ;;
  *) echo "RONIN_CORE_SMOKE_FAIL: unexpected version output"; exit 1 ;;
esac
printf '%s\n' "$VERSION" "RONIN_CORE_SMOKE_OK"
