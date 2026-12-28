[English](troubleshooting.md) | **Tiếng Việt**

# Cách sửa theo triệu chứng

Tìm đúng cái bạn đang thấy, **kiểm tra xem box của bạn có thật sự bị không**, thử cách sửa, được rồi mới đưa vào bản build. Các cách này rút ra từ việc làm thật trên một box Amlogic có driver Android 11, chạy Android 16. Box khác có thể bị giống vậy vì lý do khác. Không có gì ở đây tự động áp dụng.

Các dòng `setprop` cần chạy `adb root` trước. Giá trị bắt đầu bằng `ro.` không thử được trên box đang chạy: phải thêm vào `system.prop` trong cấu hình build.

## Tốc độ và hình ảnh

**Mở app rất chậm, mỗi app khoảng 3 giây**
- Kiểm tra: `adb shell logcat -d | grep -i lmkd` thấy nó thoát rồi chạy lại liên tục.
- Nguyên nhân: driver cũ đòi kiểu quản lý bộ nhớ mà Android 16 không còn.
- Giữ lại: `ro.lmk.use_new_strategy=true`

**Giao diện chỉ mượt cỡ 30 khung/giây**
- Kiểm tra: `adb shell dumpsys SurfaceFlinger --latency` thấy cứ hai nhịp màn hình mới có một khung mới.
- Thử: `adb shell setprop debug.sf.enable_gl_backpressure 0`, rồi `adb shell stop` và `adb shell start`.
- Giữ lại: `debug.sf.enable_gl_backpressure=0`

**Video giật dù app không rớt khung**
- Kiểm tra: app báo không rớt khung, nhưng số khung lên màn hình ít hơn số khung app gửi.
- Thử: `adb shell setprop persist.sys.phh.enable_sf_hwc_backpressure false`, rồi `stop` và `start`. Box bị đúng lỗi này đã tăng từ 18 lên 57 khung/giây.
- Giữ lại: `persist.sys.phh.enable_sf_hwc_backpressure=false`

**YouTube báo "This video format is not supported"**
- Kiểm tra: lỗi xảy ra khi chưa đăng nhập.
- Nguyên nhân: mọi định dạng của video đó đều cần khóa bản quyền mà box không có bộ giải mã bảo mật. Đăng nhập thì xem được. Không có cách vượt qua, và không nên tìm.

## Bluetooth

**Loa ngắt khi tạm dừng nhạc, hoặc Bluetooth sập khi bật**
- Kiểm tra: chip là Amlogic W1 (`adb shell lsmod` có `vlsicomm`), và log Bluetooth dừng ở lệnh `HCI_Enhanced_Flush` không được trả lời, hoặc `hci_layer` dừng vì sự kiện lạ.
- Giữ lại: `fixes/amlogic-w1-bluetooth.patch`. Đối chứng: có bản vá đạt 30/30 lần; bỏ ra thì lỗi lại ngay vòng đầu. Chip khác không cần.

**Bluetooth tắt sau lần khởi động đầu**
- Kiểm tra: bật tay thì chạy, và log cho thấy nó sập trước khi module Wi-Fi/Bluetooth được nạp.
- Giữ lại: `fixes/bluetooth-late-start/`, điền tên module của chip box bạn.

**Loa hay không kết nối được ở lần đầu**
- Thử: `adb shell setprop bluetooth.core.classic.page_timeout 16384`, rồi tắt bật Bluetooth. Box sẽ chờ khoảng 10 giây thay vì 5.
- Giữ lại: `bluetooth.core.classic.page_timeout=16384`

## Đồng hồ, ngủ và điều khiển

**Đồng hồ LED mặt trước lệch vài giờ**
- Kiểm tra: số giờ lệch đúng bằng múi giờ của bạn, còn giờ trên TV thì đúng.
- Nguyên nhân: driver LED dùng múi giờ của kernel, mà Android 16 không còn đặt nữa.
- Giữ lại: `fixes/kernel-timezone/`

**Box tự thức, đèn chớp, hoặc mất mạng dây khi ngủ**
- Kiểm tra: `adb shell dmesg | grep -i suspend` thấy ngủ rồi thức liên tục.
- Thử: `adb shell 'echo tv_no_suspend > /sys/power/wake_lock'`; khởi động lại là hết.
- Giữ lại: `fixes/no-kernel-suspend.rc`. Box ấm hơn một chút.

**Bật TV mà box không thức**
- Kiểm tra: HDMI-CEC đã bật ở TV và box, và `adb shell dumpsys hdmi_control` có lệnh đổi đường tín hiệu.
- Giữ lại: `ro.hdmi.cec.source.playback_device_action_on_routing_control=wake_up_and_send_active_source`

**Phím Back ở màn hình chính không về đầu trang**
- Thử: `adb shell setprop persist.wm.debug.predictive_back 0`, rồi khởi động lại.
- Giữ lại: `persist.wm.debug.predictive_back=0`

## Khi build

| Triệu chứng | Nguyên nhân và cách sửa |
|---|---|
| Máy đứng ở bước `Running globs` | Bước này ăn rất nhiều RAM. Bật đủ swap, dùng `scripts/build.sh` |
| Máy đứng khi build và đóng gói cùng lúc | Ổ đĩa nghẽn dù còn RAM. Làm từng việc. `packrom.py` tự từ chối khi đang build |
| Nạp ROM ký khóa khác, app hệ thống lỗi | Khóa đổi thì phải xóa dữ liệu khi nạp |

## Chưa có

Đổi tần số 24/25 khung cho phim, TV 4K, HDR.
