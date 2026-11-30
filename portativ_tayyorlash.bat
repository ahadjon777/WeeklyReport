@echo off
chcp 65001 >nul
REM === INTERNET BOR kompyuterda bir marta ishlatiladi ===
REM Python va barcha kutubxonalarni shu papka ichiga joylaydi.
REM Natija: papkani serverga ko'chirasiz, serverga Python o'rnatish SHART EMAS.
cd /d "%~dp0"
set "VPY="
if exist venv\Scripts\python.exe set "VPY=venv\Scripts\python.exe"
if not defined VPY if exist .venv\Scripts\python.exe set "VPY=.venv\Scripts\python.exe"
if not defined VPY set "VPY=python"

for /f "tokens=2" %%v in ('"%VPY%" --version') do set "PYVER=%%v"
for /f "tokens=1,2 delims=." %%a in ("%PYVER%") do set "MM=%%a%%b"
echo Python versiyasi: %PYVER%

echo [1/4] Python ^(portativ^) yuklanmoqda...
if exist python rmdir /s /q python
powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/%PYVER%/python-%PYVER%-embed-amd64.zip' -OutFile 'python_embed.zip'"
if errorlevel 1 goto FAIL
powershell -NoProfile -Command "Expand-Archive -Force 'python_embed.zip' 'python'"
if errorlevel 1 goto FAIL
del python_embed.zip

echo [2/4] Sozlanmoqda...
(
echo python%MM%.zip
echo .
echo ..\libs
echo ..
echo import site
)> "python\python%MM%._pth"

echo [3/4] Kutubxonalar libs papkasiga o'rnatilmoqda...
if exist libs rmdir /s /q libs
"%VPY%" -m pip install -r requirements.txt --target libs
if errorlevel 1 goto FAIL

echo [4/4] Tekshirilmoqda...
python\python.exe -c "import django, docx, lxml.etree, openpyxl, waitress, whitenoise; print('Kutubxonalar OK, django', django.__version__)"
if errorlevel 1 goto FAIL
python\python.exe manage.py check
if errorlevel 1 goto FAIL

echo.
echo ====================================================
echo TAYYOR. Endi butun papkani serverga ko'chiring:
echo   - venv, wheels papkalari va db.sqlite3 KERAK EMAS
echo   - python va libs papkalari KERAK
echo Serverda: ishga_tushirish.bat ni ikki marta bosing.
echo ====================================================
pause
exit /b 0

:FAIL
echo.
echo XATO yuz berdi. Yuqoridagi matnni yuboring.
pause
exit /b 1
