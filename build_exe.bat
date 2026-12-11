@echo off
rem Dong goi thanh 1 file QuanLyChayNgam.exe (khong can cai Python tren may dung).
rem Can Python 3.8+ 64-bit. Tao venv rieng, cai PyInstaller, build vao thu muc dist\.
cd /d "%~dp0"
if not exist ".venv-build\Scripts\python.exe" python -m venv .venv-build || goto :loi
".venv-build\Scripts\python.exe" -m pip install --quiet --upgrade pyinstaller || goto :loi
".venv-build\Scripts\pyinstaller.exe" --noconfirm --clean --onefile --noconsole --name QuanLyChayNgam ^
  --add-data "trang.html;." may_chu.py || goto :loi
echo.
echo Xong: dist\QuanLyChayNgam.exe
exit /b 0
:loi
echo Build loi.
exit /b 1
