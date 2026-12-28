[![English](https://img.shields.io/badge/English-view-555555?style=for-the-badge)](README.md) [![Tiếng Việt](https://img.shields.io/badge/Ti%E1%BA%BFng_Vi%E1%BB%87t-%C4%91ang_xem-2ea44f?style=for-the-badge)](README.vi.md)

# Build ROM Android TV cho box Amlogic của bạn

Bộ skill cho [Claude Code](https://claude.com/claude-code), làm theo **chính box của bạn**: đọc box, cho biết có hợp không, rồi dẫn từng bước bằng tiếng Việt tới file ROM nạp được. Bạn không cần biết trước về build ROM.

## Kiểm tra box trước, không đổi gì cả

Còn phân vân thì bắt đầu từ đây. Phần này **chỉ đọc** box của bạn. Không nạp, không xóa, không cài gì vào box, và dừng lúc nào cũng được. Cần máy Linux có Claude Code, `git` và `adb`.

```bash
git clone https://github.com/duckhynh/amlogic-tv-rom-skills.git
cd amlogic-tv-rom-skills
claude
```

Rồi gõ: **box của tôi có hợp không?**

Bạn bật gỡ lỗi (ADB) trong Cài đặt của box, rồi nhận câu trả lời như sau:

| Box của bạn | Bạn được cho biết |
|---|---|
| Amlogic, Android 11 trở lên, có Treble | Hợp với loại hệ thống nào (32 hay 64-bit) và cần tìm file firmware nào |
| Có điều đáng ngờ, ví dụ driver cũ hơn (Android 9 hoặc 10) | Từng điều được giải thích, bạn quyết định |
| Chip hãng khác, hoặc không có Treble | `DO NOT PROCEED` (không nên làm), trước khi bạn tốn công tốn tiền |

Muốn làm tiếp thì gõ **build ROM cho box của tôi**. Trước mỗi bước bạn đều được hỏi, và hôm khác quay lại chỉ cần gõ **làm tiếp**.

## Trước khi nạp

- **Nạp ROM xóa hết dữ liệu trên box và có thể làm hỏng box.** Bạn tự chịu rủi ro.
- Vì vậy chưa nạp gì khi bạn chưa có file `.img` gốc đúng box **và** chưa thử vào chế độ nạp. File đó là đường quay về.
- File của chip hay bản mạch khác, file hỏng, firmware không hợp đều bị từ chối.
- Đúc kết từ việc làm một ROM thật cho một box Amlogic. Box khác chưa được kiểm chứng, và cả bộ chưa được chạy trọn từ đầu tới cuối.

## Cần có

- TV box chip **Amlogic**, vào được Cài đặt để bật gỡ lỗi (ADB). Rockchip và Allwinner chưa hỗ trợ.
- **File firmware `.img` đúng box của bạn.** Đây là đường cứu máy và là khung làm ROM. Chưa có thì bạn được chỉ phải tìm file nào.
- Máy Linux, xem bảng dưới.
- Một máy Windows và dây USB hai đầu A để nạp bằng USB Burning Tool.

## Cấu hình máy build

| | Chỉ thử ROM dựng sẵn | Tự build: **tối thiểu** | Tự build: **khuyên dùng** |
|---|---|---|---|
| CPU | x86 64-bit bất kỳ | x86 64-bit, 6 nhân | 8 nhân / 16 luồng trở lên |
| RAM | 8 GB | 24 GB, thêm swap cho đủ khoảng 64 GB | 64 GB, có thêm swap |
| Ổ trống | 20 GB | SSD 300 GB | SSD NVMe 500 GB trở lên |
| Hệ điều hành | Linux 64-bit, Python 3.10+ | Linux 64-bit, glibc 2.17+, Python 3.10+ | Ubuntu 24.04 hoặc Linux Mint 22 |
| Mạng | Tải khoảng 0,6 GB | Không giới hạn dung lượng, mã nguồn chiếm hơn 100 GB trên ổ | Nhanh, không giới hạn |

- **Số liệu từ đâu:** một lần build Android TV 16 thật trên laptop i7-11800H 8 nhân, RAM 24 GB kèm swap, Linux Mint 22.3. Mã nguồn và kết quả build chiếm khoảng 180 GB. Mức tối thiểu 6 nhân chúng tôi chưa thử.
- **Google yêu cầu cao hơn:** [ít nhất 64 GB RAM và 400 GB ổ trống](https://source.android.com/docs/setup/start/requirements), và cho biết build đầy đủ mất khoảng 6 giờ trên máy 6 nhân, 64 GB. Ít RAM hơn thì lâu hơn.
- RAM dưới 64 GB thì bắt buộc có swap. Không có swap, máy dễ bị treo.
- macOS, Windows, WSL và máy ảo chưa được thử.

Kiểm tra máy của bạn bằng `python3 scripts/hostcheck.py 2`.

## Các bước

1. Kiểm tra máy tính
2. Đọc thông số box (không đổi gì trên box)
3. Có file `.img` cứu đúng box. **Chưa có thì dừng ở đây**
4. So box với file: thử được, chưa chắc, hay không nên làm
5. Thử một ROM dựng sẵn xem box có lên hình không
6. Tải mã nguồn, build ROM Android TV
7. Đóng gói, kiểm tra, nạp
8. Sửa lỗi

## Chưa làm được

- Chia lại phân vùng khi ROM gốc dành quá ít chỗ cho hệ thống, và tắt kiểm tra chữ ký khởi động (AVB). Cả hai được nhận ra và dừng lại.
- Tự phát hiện khi lấy nhầm file hệ thống 32-bit và 64-bit. Mới có bảng hướng dẫn chọn.
- Nạp từ Linux.
- App Google không đi kèm. ROM build ra dùng màn hình chính đơn giản của AOSP.

Cấu hình build được tạo từ thông số box của bạn, 32 hoặc 64-bit. Cả hai mẫu đều nạp được vào hệ thống build, nhưng **chưa mẫu nào được build trọn ở dạng này**. Mẫu 64-bit chưa chạy trên box nào.

## Trong repo

| Đường dẫn | Nội dung |
|---|---|
| `.claude/skills/` | 7 skill, tự nhận khi mở repo |
| `scripts/` | Công cụ, chạy với `--help` để xem cách dùng |
| [`docs/troubleshooting.vi.md`](docs/troubleshooting.vi.md) | Cách sửa theo triệu chứng: kiểm tra, thử, giữ lại |
| `templates/` | Mẫu cấu hình Android TV |
| `fixes/` | Các bản sửa tùy chọn, chỉ dùng khi box của bạn có đúng triệu chứng |

Skill và công cụ viết bằng tiếng Anh, nhưng Claude trả lời bằng tiếng Việt khi bạn hỏi tiếng Việt. Dữ liệu box của bạn nằm trong `boxes/` và `build/`, không bao giờ lên git. Chạy bài thử: `python3 -m unittest discover tests`.

## Đóng góp

Mỗi báo cáo đều giúp người có cùng box. Chạy được hay dừng giữa chừng, hãy [gửi báo cáo box](https://github.com/duckhynh/amlogic-tv-rom-skills/issues/new?template=box-report.yml). Đừng gửi firmware, app hay log có thông tin riêng. Chạy `python3 scripts/scan_private.py` trước khi gửi pull request.

## Giấy phép

Apache-2.0. Bản vá trong `fixes/` sửa mã AOSP, cũng theo Apache-2.0. Repo không chứa và không liên kết tới firmware của hãng.
