# Quản lý ứng dụng chạy ngầm (Windows)

**[English](README.md)**

Một trang web nhỏ chạy trên máy bạn, liệt kê **các ứng dụng do bạn tự viết** đang chạy ngầm: script Python, Node,
file `.bat`, bot, server AI… thay vì hàng trăm dòng `python.exe` giống hệt nhau trong Trình quản lý tác vụ.
Bạn đóng, mở, khởi động lại, đọc log và xem mỗi ứng dụng ăn bao nhiêu **CPU, RAM, GPU** của máy.

![Trang chính](anh/trang-chinh.png)

## Vì sao làm

Chạy nhiều bot, server AI, script tự động cùng lúc thì rất dễ:

- quên cái nào đang chạy, mở trùng 2–3 bản cùng một chương trình mà không biết;
- máy chậm mà không rõ ứng dụng nào đang chiếm CPU, RAM hay card màn hình;
- tắt một cửa sổ đen rồi không nhớ lệnh để bật lại.

## Tính năng

- **Tự tìm ứng dụng của bạn.** Tiến trình Python, Node, cmd, PowerShell… có file nằm ở ổ D:, E:… hoặc trong thư
  mục người dùng (trừ AppData). Không cần cài đặt gì. Tiến trình con gom vào ứng dụng cha, tên lấy theo thư mục.
- **Báo bản trùng** khi 2 bản chạy từ cùng một thư mục.
- **Đóng / Mở / Khởi động lại.** Đóng tắt cả cây tiến trình. Ứng dụng đã tắt vẫn nằm trong danh sách, bấm **Mở**
  là chạy lại đúng lệnh, đúng thư mục, đúng biến môi trường (ví dụ `PORT`). Biến có chữ KEY / TOKEN / SECRET /
  PASS… **không** được lưu.
- **Log.** Ứng dụng mở từ trang chạy không hiện cửa sổ đen; mọi chữ nó in ra được ghi vào `log\`, xem trực tiếp bằng
  **⋯ → Xem log**. Ứng dụng thoát ngay khi mở (thiếu thư viện, trùng cổng…) thì trang báo luôn mấy dòng log cuối.
- **Tự bật lại khi bị sập** (bật riêng cho từng ứng dụng). Tối đa 5 lần trong 10 phút, sập liên tục thì tự ngừng.
  Bạn tự bấm Đóng thì không bật lại.
- **% sức máy theo từng ứng dụng:** `CPU 1,6% · RAM 2,1% · GPU 2,2%`, kèm "tính x%" khi card đang làm việc.
  Đo được card NVIDIA, AMD, Intel (bộ đếm hiệu năng của Windows).
- **Cảnh báo quá tải (chỉ đọc số).** Đặt ngưỡng trong Cài đặt: RAM cả máy vượt 85 %, CPU cả máy vượt 90 % suốt
  60 giây, một ứng dụng vượt 90 % **một nhân** suốt 5 phút (script bị treo vòng lặp), một ứng dụng dùng quá N GB RAM.
  Ứng dụng chuyển màu đỏ và trên đầu trang có băng liệt kê cái gì đang vượt. Cảnh báo **không** tự đóng hay sửa gì —
  bạn tự quyết. CPU từng ứng dụng tính theo một nhân vì script treo một luồng chỉ hiện ~5 % trên máy 20 luồng.
- **Cổng mạng đang mở của từng ứng dụng:** `TCP 127.0.0.1:8000`, `UDP 0.0.0.0:5353`… Cổng nghe ở `0.0.0.0` / `::`
  được đánh dấu ⚠ vì máy khác trong mạng LAN gọi vào được — tiện để phát hiện bot hay server AI tưởng chỉ chạy nội bộ
  mà lại mở ra ngoài. Đọc từ `netstat -ano`, không mở hay đóng cổng nào.
- **3 que đo kiểu nhiệt kế** cho cả máy. Bấm Đóng/Mở thì có vạch đứt ghi mức cũ và số tăng/giảm.
- **Cài đặt ngay trên trang**, không phải sửa JSON: đổi tên, đánh dấu *cẩn thận* (hỏi kỹ trước khi đóng), ẩn ứng
  dụng, chọn thư mục quét, thêm ứng dụng chưa chạy, đổi ngôn ngữ (Tiếng Việt / English).
- **Nhẹ:** khoảng 30 MB RAM, chỉ dùng thư viện chuẩn. Tự tắt sau 10 phút không ai mở trang (trừ khi có ứng dụng bật
  tự bật lại).

![Menu ⋯](anh/menu.png)

![Xem chi tiết](anh/xem-chi-tiet.png)

## Cài đặt

**Cách 1 — không cần Python:** tải `QuanLyChayNgam.exe` ở mục [Releases](../../releases) rồi bấm đúp.
Windows SmartScreen có thể cảnh báo vì file chưa ký số: bấm *Thông tin thêm → Vẫn chạy*. Cài đặt và dữ liệu lưu cạnh
file `.exe`.

**Cách 2 — có Python 3.8+ (64-bit):** tải mã nguồn (**Code → Download ZIP** hoặc `git clone`) rồi bấm đúp
**`chay.bat`**. Không cần `pip install` gì.

Trang mở ở `http://127.0.0.1:3099`. Bấm lần nữa chỉ mở lại trình duyệt.

| Lệnh | |
|---|---|
| `python may_chu.py` | bật trang và mở trình duyệt |
| `python may_chu.py --demo` | dữ liệu giả, để xem thử giao diện |
| `python may_chu.py --quet` | in danh sách ra màn hình (JSON) |
| `python may_chu.py --cong 3100` | đổi cổng |
| `python kiem_tra.py` | tự kiểm tra bằng ứng dụng giả (không đụng ứng dụng thật) |
| `build_exe.bat` | tự đóng gói `dist\QuanLyChayNgam.exe` |

## Hỏi đáp

**Ứng dụng của tôi không hiện.** Có thể nó nằm ở ổ C: ngoài thư mục người dùng. Mở **⚙ Cài đặt** và thêm thư mục.
Tiến trình do extension của VS Code / Cursor tự sinh thì cố ý bỏ qua; chương trình bạn chạy trong *terminal* của
chúng thì vẫn hiện.

**Có thấy ứng dụng chạy bằng quyền Administrator không?** Chỉ thấy tên. Muốn đọc cả dòng lệnh thì chạy trang bằng
quyền Administrator.

**Dữ liệu nằm đâu?** `cau_hinh.json` (cài đặt), `da_thay.json` (ứng dụng đã thấy và cách mở lại) và thư mục `log\`,
cạnh chương trình. Chỉ nằm trên máy bạn và đã có trong `.gitignore`.

## An toàn

- Trang chỉ nghe ở `127.0.0.1`, máy khác trong mạng không vào được.
- Mọi thao tác cần header riêng (trang web lạ không gửi được) và `Host` đúng (chống DNS rebinding).
- Chỉ đóng được tiến trình đang có trong danh sách; chỉ mở được thư mục có trong danh sách.
- Đọc dòng lệnh của tiến trình cùng tài khoản bằng `ReadProcessMemory`, không cần quyền admin.

## Giới hạn

- Chỉ chạy trên Windows 10/11.
- Mở/Khởi động lại chạy lại đúng dòng lệnh cũ. Chương trình cần đăng nhập hay bấm gì lúc khởi động thì vẫn phải tự làm.
- % CPU của từng ứng dụng cần hai lần quét mới có số (khoảng 4 giây sau khi mở trang).

## Đóng góp

Rất hoan nghênh báo lỗi và pull request — xem [CONTRIBUTING.md](CONTRIBUTING.md). Chạy `python kiem_tra.py` trước
khi gửi thay đổi.

## Giấy phép

MIT — xem [LICENSE](LICENSE).
