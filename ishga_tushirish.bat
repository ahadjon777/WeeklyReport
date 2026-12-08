@echo off
chcp 65001 >nul
REM === PORTATIV variant: serverga Python o'rnatish shart emas ===
cd /d "%~dp0"
if not exist python\python.exe (
  echo XATO: python papkasi topilmadi. Papka to'liq ko'chirilmagan.
  pause
  exit /b 1
)
set "PY=python\python.exe"

if not exist db.sqlite3 (
  echo Birinchi ishga tushirish: baza yaratilmoqda...
  "%PY%" manage.py migrate
  if errorlevel 1 goto ERR
  echo.
  echo Rahbar ^(admin^) hisobini yarating:
  "%PY%" manage.py createsuperuser
)
if exist port.txt set /p HISOBOT_PORT=<port.txt
"%PY%" manage.py migrate --noinput
if errorlevel 1 goto ERR
"%PY%" manage.py collectstatic --noinput >nul

:LOOP
"%PY%" serve.py
echo.
echo Server to'xtadi. 5 soniyadan keyin qayta ishga tushadi... ^(to'xtatish: oynani yoping^)
timeout /t 5 >nul
goto LOOP
:ERR
echo.
echo Dastur xato bilan to'xtadi. Yuqoridagi matnni yuboring.
pause
