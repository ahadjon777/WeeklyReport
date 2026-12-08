@echo off
chcp 65001 >nul
REM === SERVER KOMPYUTERDA BIR MARTA: tarmoq porti, uxlamaslik, avtomatik ishga tushish ===
cd /d "%~dp0"
net session >nul 2>&1
if errorlevel 1 (
  echo Administrator huquqi so'ralmoqda... "Ha" ni bosing.
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
set "PORT=8000"
if exist port.txt set /p PORT=<port.txt

echo [1/3] Xavfsizlik devorida %PORT%-port ochilmoqda...
netsh advfirewall firewall delete rule name="WeeklyReport" >nul 2>&1
netsh advfirewall firewall add rule name="WeeklyReport" dir=in action=allow protocol=TCP localport=%PORT% profile=any >nul
if errorlevel 1 (echo    XATO: port ochilmadi) else (echo    OK)

echo [2/3] Kompyuter uxlab qolmasligi sozlanmoqda...
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change monitor-timeout-ac 0
echo    OK

echo [3/3] Kompyuter yoqilganda server o'zi ishga tushadigan qilinmoqda...
set "TARGET=%~dp0ishga_tushirish.bat"
if not exist python\python.exe set "TARGET=%~dp0run.bat"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\WeeklyReport server.lnk'); $s.TargetPath='%TARGET%'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"
if errorlevel 1 (echo    XATO: avtostart sozlanmadi) else (echo    OK)

echo.
echo ====================================================
echo TAYYOR. Endi serverni ishga tushiring: ishga_tushirish.bat
echo Xodimlar manzili:  http://SERVER_IP:%PORT%
echo ====================================================
pause
