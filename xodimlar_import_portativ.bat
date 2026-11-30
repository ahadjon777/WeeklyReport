@echo off
chcp 65001 >nul
REM === PORTATIV variant: xodimlar.csv dan xodimlarni qo'shadi, parollar.csv yaratadi ===
cd /d "%~dp0"
python\python.exe manage.py import_employees xodimlar.csv --out parollar.csv
pause
