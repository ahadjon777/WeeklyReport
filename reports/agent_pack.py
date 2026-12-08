"""Eslatma dasturini serverning o'zidan yuklab olish: .exe va internet shart emas.

Server papkasidagi portativ Python (python/) va agent/weekly_agent.py zip ichiga joylanadi;
sozlamalar (server manzili va xodim logini) avtomatik yoziladi.
"""
import io
import zipfile
from pathlib import Path

from django.conf import settings

TOP = "WeeklyReport_eslatma"

START_VBS = '''Set fso = CreateObject("Scripting.FileSystemObject")
d = fso.GetParentFolderName(WScript.ScriptFullName)
CreateObject("WScript.Shell").Run """" & d & "\\python\\python.exe"" """ & d & "\\weekly_agent.py""", 0, False
'''

INSTALL_BAT = r'''@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "APP=%LOCALAPPDATA%\WeeklyReport"
echo ==== WeeklyReport eslatma dasturini o'rnatish ====
echo.
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*WeeklyReport*weekly_agent*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1
timeout /t 1 >nul
if not exist "%APP%" mkdir "%APP%"
xcopy /e /i /y /q python "%APP%\python" >nul
copy /y weekly_agent.py "%APP%\weekly_agent.py" >nul
copy /y agent_config.ini "%APP%\agent_config.ini" >nul
copy /y start_agent.vbs "%APP%\start_agent.vbs" >nul
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\WeeklyReport eslatma.lnk" >nul 2>&1
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\WeeklyReport eslatma.lnk'); $s.TargetPath='wscript.exe'; $s.Arguments='\"%APP%\start_agent.vbs\"'; $s.WorkingDirectory='%APP%'; $s.Save()"
if errorlevel 1 (
  echo XATO: avtomatik ishga tushirish sozlanmadi.
  pause
  exit /b 1
)
wscript.exe "%APP%\start_agent.vbs"
timeout /t 2 >nul
echo.
echo O'rnatildi. Kompyuter yoqilganda dastur o'zi ishga tushadi.
echo Hozir sinov eslatma oynasi chiqadi...
"%APP%\python\python.exe" "%APP%\weekly_agent.py" --test
echo.
pause
'''

UNINSTALL_BAT = r'''@echo off
chcp 65001 >nul
set "APP=%LOCALAPPDATA%\WeeklyReport"
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*WeeklyReport*weekly_agent*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\WeeklyReport eslatma.lnk" >nul 2>&1
timeout /t 1 >nul
rmdir /s /q "%APP%" >nul 2>&1
echo Eslatma dasturi o'chirildi.
pause
'''


def python_dir():
    return Path(settings.BASE_DIR) / "python"


def agent_available():
    return (python_dir() / "python.exe").exists() and (Path(settings.BASE_DIR) / "agent" / "weekly_agent.py").exists()


def _crlf(text):
    return text.replace("\r\n", "\n").replace("\n", "\r\n")


def build_agent_zip(server, username):
    """zip baytlarini qaytaradi (python/ papkasi yo'q bo'lsa, None)."""
    if not agent_available():
        return None
    py = python_dir()
    pth = next(py.glob("python*._pth"), None)
    stem = pth.stem if pth else "python312"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(py.rglob("*")):
            if not f.is_file() or f.suffix == ".pth" or f.name.endswith("._pth") or "__pycache__" in f.parts:
                continue
            z.write(f, f"{TOP}/python/{f.relative_to(py).as_posix()}")
        # Agent uchun oddiy yo'l sozlamasi (loyiha libs/ papkasisiz)
        z.writestr(f"{TOP}/python/{stem}._pth", _crlf(f"{stem}.zip\n.\n"))
        z.write(Path(settings.BASE_DIR) / "agent" / "weekly_agent.py", f"{TOP}/weekly_agent.py")
        z.writestr(f"{TOP}/agent_config.ini", _crlf(f"[agent]\nserver={server}\nusername={username}\n"))
        z.writestr(f"{TOP}/start_agent.vbs", _crlf(START_VBS))
        z.writestr(f"{TOP}/ornatish.bat", _crlf(INSTALL_BAT))
        z.writestr(f"{TOP}/olib_tashlash.bat", _crlf(UNINSTALL_BAT))
    return buf.getvalue()
