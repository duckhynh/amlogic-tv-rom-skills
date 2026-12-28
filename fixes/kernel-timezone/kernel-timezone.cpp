// Some LED clock drivers (such as meson-vfd) show kernel time in the kernel's own time zone. Android used to
// pass that zone to the kernel, but Android 16 no longer does, so the clock would show UTC.
#include <stdio.h>
#include <sys/time.h>
#include <time.h>

int main() {
    // Many boxes have no clock battery and start in 1970, when many zones had another offset. Until the network
    // has set the time, use the zone's offset at the end of 2026 instead.
    constexpr time_t kOldestRealTime = 1798416000;  // 2026-12-28 00:00 UTC
    time_t now = time(nullptr);
    if (now < kOldestRealTime) now = kOldestRealTime;
    struct tm local;
    if (localtime_r(&now, &local) == nullptr) return 1;

    // The kernel shifts the system clock on the first call that sets a non-zero zone, so make the
    // first call with zero.
    struct timezone zone = {};
    if (settimeofday(nullptr, &zone) != 0) {
        perror("settimeofday");
        return 1;
    }
    zone.tz_minuteswest = -local.tm_gmtoff / 60;
    if (settimeofday(nullptr, &zone) != 0) {
        perror("settimeofday");
        return 1;
    }
    return 0;
}
