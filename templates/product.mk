# Android TV GSI, @BITS@, for the @MODEL@ box
# Generated from templates/ by scripts/newdevice.py.
PRODUCT_IS_ATV := true
# The first locale is the default language
PRODUCT_LOCALES := en_US vi_VN

# --- AOSP Android TV ---
@CORE@$(call inherit-product, device/google/atv/products/atv_generic_system.mk)
$(call inherit-product, device/google/atv/products/atv_system_ext.mk)
$(call inherit-product, device/google/atv/products/atv_product.mk)
$(call inherit-product-if-exists, frameworks/base/data/sounds/AudioTv.mk)
PRODUCT_PACKAGES += LeanbackIME
# Two-panel Settings; overrides the single-panel TvSettings
PRODUCT_PACKAGES += TvSettingsTwoPanel
# Marks the device as provisioned at first boot, in place of Google's SetupWraith
PRODUCT_PACKAGES += TvProvision
PRODUCT_CHARACTERISTICS := tv

# --- TrebleDroid runtime, without phone/vendor-specific helpers ---
SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS += device/phh/treble/sepolicy
SELINUX_IGNORE_NEVERALLOWS := true
PRODUCT_PACKAGES += \
    audio.sysbta.default \
    android.hardware.bluetooth.audio-service-system \
    treble-environ-rc \
    bootctl \
    vintf \
    lptools \
    simg2img_simple \
    resetprop_phh \
    evgrab \
    healthd
PRODUCT_COPY_FILES += \
    device/phh/treble/bluetooth/audio/config/sysbta_audio_policy_configuration.xml:$(TARGET_COPY_OUT_SYSTEM)/etc/sysbta_audio_policy_configuration.xml \
    device/phh/treble/bluetooth/audio/config/sysbta_audio_policy_configuration_7_0.xml:$(TARGET_COPY_OUT_SYSTEM)/etc/sysbta_audio_policy_configuration_7_0.xml \
    frameworks/av/services/audiopolicy/config/usb_audio_policy_configuration.xml:system/etc/usb_audio_policy_configuration.xml \
    frameworks/av/services/audiopolicy/config/a2dp_audio_policy_configuration_7_0.xml:system/etc/a2dp_audio_policy_configuration_7_0.xml \
    frameworks/av/services/audiopolicy/config/a2dp_audio_policy_configuration.xml:system/etc/a2dp_audio_policy_configuration.xml \
    device/phh/treble/files/fake_audio_policy_volume.xml:system/etc/fake_audio_policy_volume.xml \
    device/phh/treble/vndk-detect:system/bin/vndk-detect \
    device/phh/treble/vndk.rc:system/etc/init/vndk.rc \
    device/phh/treble/rw-system.sh:system/bin/rw-system.sh \
    device/phh/treble/phh-on-boot.sh:system/bin/phh-on-boot.sh \
    device/phh/treble/phh-on-data.sh:system/bin/phh-on-data.sh \
    device/phh/treble/phh-prop-handler.sh:system/bin/phh-prop-handler.sh \
    device/phh/treble/fixSPL/getSPL.arm:system/bin/getSPL \
    device/phh/treble/twrp/busybox-armv7l:system/bin/busybox_phh \
    device/phh/treble/files/adbd.rc:system/etc/init/adbd.rc

# --- Hardware features of the box ---
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.bluetooth.xml:system/etc/permissions/android.hardware.bluetooth.xml \
    frameworks/native/data/etc/android.hardware.bluetooth_le.xml:system/etc/permissions/android.hardware.bluetooth_le.xml \
    frameworks/native/data/etc/android.hardware.usb.host.xml:system/etc/permissions/android.hardware.usb.host.xml \
    frameworks/native/data/etc/android.hardware.wifi.xml:system/etc/permissions/android.hardware.wifi.xml \
    frameworks/native/data/etc/android.hardware.ethernet.xml:system/etc/permissions/android.hardware.ethernet.xml \
    frameworks/native/data/etc/android.hardware.hdmi.cec.xml:system/etc/permissions/android.hardware.hdmi.cec.xml

# --- AOSP home screen. This ROM has no Google apps. ---
PRODUCT_PACKAGES += TvSampleLeanbackLauncher

# --- GSI rules ---
include build/make/target/product/gsi_release.mk
# Keep only the VNDK that matches the vendor partition of the box
PRODUCT_EXTRA_VNDK_VERSIONS := @VNDK@

PRODUCT_PRODUCT_PROPERTIES += \
    ro.control_privapp_permissions=log \
    ro.setupwizard.mode=OPTIONAL \
    debug.fdsan=warn_once

PRODUCT_NAME := tv_@ID@
PRODUCT_DEVICE := @ID@_tv
PRODUCT_BRAND := google
PRODUCT_SYSTEM_BRAND := google
PRODUCT_MODEL := @MODEL@
