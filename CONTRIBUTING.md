# Contributing / Đóng góp

Thanks for helping! · Cảm ơn bạn đã góp sức!

## Ground rules / Nguyên tắc

- **Standard library only.** No `pip install` for users. The project must keep running from a single `may_chu.py` + `trang.html`.
  · Chỉ dùng thư viện chuẩn; người dùng không phải cài thêm gì.
- **Windows only**, Python 3.8+ 64-bit.
- **Never store secrets.** Environment variables matching KEY / TOKEN / SECRET / PASS / AUTH / COOKIE / CRED / SESSION
  are dropped before saving. Keep it that way. · Không lưu khoá bí mật.
- **Safe by default.** Every state-changing endpoint is POST, needs the `X-Trang` header and a valid `Host`, and only acts
  on apps that are in the list.
- UI text goes through `t("Tiếng Việt", "English")` in `trang.html`; server messages through `tb(vi, en)`.

## Before a pull request / Trước khi gửi

```
python -m py_compile may_chu.py kiem_tra.py
python kiem_tra.py
```

`kiem_tra.py` starts the page on port 3197 with a temporary data folder and two dummy apps. It never touches your real
apps. It must print `TAT CA DAT` (all passed).

## Reporting a bug / Báo lỗi

Please include: Windows version, Python version (or "exe"), GPU vendor, what you clicked, what you expected, and the
output of `python may_chu.py --quet` **with private paths removed**.
