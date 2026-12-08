"""Lokal tarmoq uchun server (Windows/Linux). Ishga tushirish: python serve.py"""
import logging
import os
import socket
import threading
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from waitress import serve  # noqa: E402

from config.wsgi import application  # noqa: E402

PORT = int(os.environ.get("HISOBOT_PORT", "8000"))
BASE = Path(__file__).resolve().parent


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def setup_logging():
    (BASE / "jurnal").mkdir(exist_ok=True)
    handler = RotatingFileHandler(
        BASE / "jurnal" / "server.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    for name in ("waitress", "weeklyreport.auto", "django.request"):
        lg = logging.getLogger(name)
        lg.setLevel(logging.INFO)
        lg.addHandler(handler)


def windows_hardening():
    """Konsolda sichqoncha bosilganda server qotib qolmasligi va kompyuter uxlab qolmasligi uchun."""
    if os.name != "nt":
        return
    try:
        import ctypes

        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-10)  # STD_INPUT_HANDLE
        mode = ctypes.c_uint32()
        if k.GetConsoleMode(h, ctypes.byref(mode)):
            # QuickEdit (0x40) ni o'chirib, Extended flags (0x80) ni yoqamiz
            k.SetConsoleMode(h, (mode.value & ~0x0040) | 0x0080)
        # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: server ishlayotganda uyqu rejimiga o'tmasin
        k.SetThreadExecutionState(0x80000001)
    except Exception:  # noqa: BLE001
        pass


def scheduler():
    """Har daqiqada avtomatik ishlarni (zaxira, hisobot) tekshiradi."""
    from reports.automation import run_due_tasks

    log = logging.getLogger("weeklyreport.auto")
    while True:
        try:
            for f in run_due_tasks():
                log.info("Tayyor: %s", f)
        except Exception:  # noqa: BLE001
            log.exception("Avtomatik ish xatosi")
        time.sleep(60)


if __name__ == "__main__":
    setup_logging()
    windows_hardening()
    threading.Thread(target=scheduler, daemon=True).start()
    print("=" * 56)
    print(" WeeklyReport ishga tushdi")
    print(f" Xodimlar shu manzilni brauzerda ochadi:  http://{local_ip()}:{PORT}")
    print(" To'xtatish: Ctrl+C yoki oynani yoping")
    print("=" * 56)
    serve(application, host="0.0.0.0", port=PORT, threads=8)
