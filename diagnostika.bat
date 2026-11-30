@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "OUT=diagnostika.txt"
set "VPY="
if exist venv\Scripts\python.exe set "VPY=venv\Scripts\python.exe"
if not defined VPY if exist .venv\Scripts\python.exe set "VPY=.venv\Scripts\python.exe"
if not defined VPY set "VPY=python"
echo Diagnostika yig'ilmoqda, 1 daqiqa kuting...
> "%OUT%" echo === WeeklyReport diagnostika ===
>> "%OUT%" echo Sana: %DATE% %TIME%
>> "%OUT%" echo.
>> "%OUT%" echo [Papka]
cd >> "%OUT%"
>> "%OUT%" echo.
>> "%OUT%" echo [Tizim Python]
python --version >> "%OUT%" 2>&1
where python >> "%OUT%" 2>&1
>> "%OUT%" echo.
>> "%OUT%" echo [venv Python]
"%VPY%" --version >> "%OUT%" 2>&1
"%VPY%" -c "import sys; print(sys.executable); print(sys.prefix); print(sys.version)" >> "%OUT%" 2>&1
>> "%OUT%" echo.
>> "%OUT%" echo [O'rnatilgan kutubxonalar]
"%VPY%" -m pip list >> "%OUT%" 2>&1
>> "%OUT%" echo.
>> "%OUT%" echo [wheels papkasi]
dir /b wheels >> "%OUT%" 2>&1
>> "%OUT%" echo.
>> "%OUT%" echo [Import tekshiruvi]
"%VPY%" -c "import django; print('django', django.__version__)" >> "%OUT%" 2>&1
"%VPY%" -c "import lxml.etree; print('lxml ok')" >> "%OUT%" 2>&1
"%VPY%" -c "import docx; print('docx ok')" >> "%OUT%" 2>&1
"%VPY%" -c "import openpyxl; print('openpyxl ok')" >> "%OUT%" 2>&1
"%VPY%" -c "import waitress; print('waitress ok')" >> "%OUT%" 2>&1
"%VPY%" -c "import whitenoise; print('whitenoise ok')" >> "%OUT%" 2>&1
>> "%OUT%" echo.
>> "%OUT%" echo [manage.py check]
"%VPY%" manage.py check >> "%OUT%" 2>&1
>> "%OUT%" echo.
>> "%OUT%" echo [Loyiha fayllari]
dir /b >> "%OUT%" 2>&1
dir /b reports >> "%OUT%" 2>&1
echo.
echo TAYYOR. Shu papkadagi diagnostika.txt faylini menga yuboring ^(chatga biriktiring^).
pause
