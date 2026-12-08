"""Server avtomatikasi: kunlik zaxira, haftalik va oylik Word hisobotni o'zi tayyorlash."""
import datetime as dt
import logging
import sqlite3
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from .exports_word import build_docx
from .me_services import is_workday, next_workday
from .periods import get_range, period_title
from .services import build_summary, employees_for

log = logging.getLogger("weeklyreport.auto")


def _dir(name):
    p = Path(settings.BASE_DIR) / name
    p.mkdir(exist_ok=True)
    return p


def backup_dir():
    return _dir("zaxira")


def reports_dir():
    return _dir("hisobotlar")


def make_backup(now=None):
    """db.sqlite3 ning xavfsiz nusxasi (ish paytida ham buzilmaydi)."""
    now = now or timezone.localtime()
    src = Path(settings.DATABASES["default"]["NAME"])
    if not src.exists():
        return None
    dst = backup_dir() / f"db_{now:%Y-%m-%d_%H%M}.sqlite3"
    s = sqlite3.connect(str(src))
    d = sqlite3.connect(str(dst))
    try:
        s.backup(d)
    finally:
        d.close()
        s.close()
    files = sorted(backup_dir().glob("db_*.sqlite3"))
    for old in files[: max(0, len(files) - settings.BACKUP_KEEP)]:
        old.unlink(missing_ok=True)
    return dst


def make_report(period, ref=None):
    """Hisobotni tayyorlab hisobotlar/ papkasiga yozadi."""
    ref = ref or timezone.localdate()
    start, end, label = get_range(period, ref)
    from django.contrib.auth import get_user_model

    boss = get_user_model()(is_staff=True, is_superuser=True)  # barcha xodimlar
    rows, totals = build_summary(employees_for(boss), start, end)
    content = build_docx(rows, totals, period, period_title(period), label, start, end, "", period == "week")
    name = {"week": "haftalik", "month": "oylik"}.get(period, period)
    dst = reports_dir() / f"{name}_{start:%Y-%m-%d}.docx"
    dst.write_bytes(content)
    return dst


def _t(value, default):
    try:
        h, m = str(value).split(":")
        return dt.time(int(h), int(m))
    except (ValueError, TypeError):
        return default


def last_workday_of(period_start, period_end):
    d = period_end
    while not is_workday(d):
        d -= dt.timedelta(days=1)
    return d


def run_due_tasks(now=None):
    """Har daqiqada chaqiriladi; bajarilishi kerak bo'lgan ishni bir marta bajaradi."""
    if not settings.AUTO_TASKS:
        return []
    now = now or timezone.localtime()
    today, t = now.date(), now.time()
    done = []

    if t >= _t(settings.BACKUP_TIME, dt.time(12, 30)):
        if not list(backup_dir().glob(f"db_{today:%Y-%m-%d}_*.sqlite3")):
            done.append(make_backup(now))

    if t >= _t(settings.REPORT_TIME, dt.time(18, 0)):
        ws, we, _ = get_range("week", today)
        if today == last_workday_of(ws, we) and not (reports_dir() / f"haftalik_{ws:%Y-%m-%d}.docx").exists():
            done.append(make_report("week", today))
        ms, me, _ = get_range("month", today)
        if today == last_workday_of(ms, me) and not (reports_dir() / f"oylik_{ms:%Y-%m-%d}.docx").exists():
            done.append(make_report("month", today))
    return done


def list_files(directory, pattern):
    items = []
    for p in sorted(directory.glob(pattern), reverse=True):
        st = p.stat()
        items.append(
            {
                "name": p.name,
                "size_kb": max(1, round(st.st_size / 1024)),
                "when": dt.datetime.fromtimestamp(st.st_mtime),
            }
        )
    return items
