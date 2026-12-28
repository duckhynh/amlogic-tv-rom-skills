# Fixes

Use one only when its check in [`docs/troubleshooting.md`](../docs/troubleshooting.md) matches your box. `<device>` is the directory made by `scripts/newdevice.py`.

| Fix | How to build it in |
|---|---|
| `amlogic-w1-bluetooth.patch` | `git apply` it in `packages/modules/Bluetooth` of the AOSP source. Made for `android-16.0.0_r2` |
| `kernel-timezone/` | Copy it to `<device>/` and add `PRODUCT_PACKAGES += kernel-timezone` to the `.mk` file |
| `bluetooth-late-start/` | Set `MODULE` in the `.sh`, then add both files to `PRODUCT_COPY_FILES`: the `.sh` to `system/bin/`, the `.rc` to `system/etc/init/` |
| `no-kernel-suspend.rc` | Add it to `PRODUCT_COPY_FILES`, to `system/etc/init/` |

All of them were in use on one real box before being renamed for this repo. The renamed files have not been built again.
