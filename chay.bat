@echo off
rem Mo trang quan ly ung dung chay ngam: http://127.0.0.1:3099 (chay an, khong cua so).
rem Bam lai lan nua chi mo lai trinh duyet. Trang tu tat khi khong ai mo 10 phut.
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw -3 "%~dp0may_chu.py" & exit /b 0)
where pythonw >nul 2>nul && (start "" pythonw "%~dp0may_chu.py" & exit /b 0)
echo Khong tim thay Python 3. Cai tu https://www.python.org/downloads/ (nho tick "Add python.exe to PATH").
pause
