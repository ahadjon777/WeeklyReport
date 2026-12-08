"""Xodimning shaxsiy statistikasi va reja yordamchilari."""
import datetime as dt
from collections import Counter, defaultdict

from django.conf import settings
from django.db.models import Count
from django.utils import timezone

from .models import PlanItem, WorkEntry
from .periods import get_range


def is_workday(d):
    return d.weekday() in settings.WORK_DAYS


def next_workday(d):
    d += dt.timedelta(days=1)
    while not is_workday(d):
        d += dt.timedelta(days=1)
    return d


def prev_workday(d):
    d -= dt.timedelta(days=1)
    while not is_workday(d):
        d -= dt.timedelta(days=1)
    return d


def recent_projects(user, limit=12):
    rows = (
        WorkEntry.objects.filter(user=user)
        .exclude(project="")
        .values("project")
        .annotate(n=Count("id"))
        .order_by("-n")[:limit]
    )
    return [r["project"] for r in rows]


def streak(user, today=None):
    """Ketma-ket hisobot topshirilgan ish kunlari soni (bugun hali yozilmagan bo'lsa, kechadan)."""
    today = today or timezone.localdate()
    days = set(
        WorkEntry.objects.filter(user=user, date__gte=today - dt.timedelta(days=400))
        .values_list("date", flat=True)
    )
    d = today if is_workday(today) else prev_workday(today)
    if d == today and d not in days:
        d = prev_workday(d)
    n = 0
    while d in days:
        n += 1
        d = prev_workday(d)
    return n


def personal_stats(user, today=None):
    today = today or timezone.localdate()
    month_start = today.replace(day=1)
    qs = WorkEntry.objects.filter(user=user)

    # Shu oy: ish kunlari va hisobot topilgan kunlar
    wd = [
        month_start + dt.timedelta(days=i)
        for i in range((today - month_start).days + 1)
    ]
    wd = [d for d in wd if is_workday(d)]
    month_days = set(
        qs.filter(date__gte=month_start, date__lte=today).values_list("date", flat=True)
    )
    reported = len([d for d in wd if d in month_days])
    month_entries = qs.filter(date__gte=month_start, date__lte=today).count()

    # 8 haftalik faollik
    ws, _, _ = get_range("week", today)
    first = ws - dt.timedelta(weeks=7)
    per_week = Counter()
    for d in qs.filter(date__gte=first, date__lte=today).values_list("date", flat=True):
        per_week[(d - first).days // 7] += 1
    weeks = []
    mx = max(per_week.values() or [1]) or 1
    for i in range(8):
        start = first + dt.timedelta(weeks=i)
        n = per_week.get(i, 0)
        weeks.append(
            {
                "label": f"{start:%d.%m}",
                "n": n,
                "height": max(4, round(n * 100 / mx)) if n else 0,
                "now": i == 7,
            }
        )

    # Oxirgi 30 kun: holatlar va loyihalar
    since = today - dt.timedelta(days=29)
    last30 = list(qs.filter(date__gte=since, date__lte=today))
    st = Counter(e.status for e in last30)
    total30 = len(last30)
    status_rows = [
        {"key": k, "name": n, "n": st.get(k, 0), "pct": round(st.get(k, 0) * 100 / total30) if total30 else 0}
        for k, n in WorkEntry.STATUS_CHOICES
    ]
    proj = Counter(e.project for e in last30 if e.project)
    top_projects = proj.most_common(5)

    # Reja bajarilishi (30 kun, muddati o'tganlar bo'yicha)
    plans = PlanItem.objects.filter(user=user, date__gte=since, date__lte=today)
    plan_total = plans.count()
    plan_done = plans.filter(status=PlanItem.STATUS_DONE).count()
    plan_pct = round(plan_done * 100 / plan_total) if plan_total else None

    cur = streak(user, today)
    total_entries = qs.count()
    done_plans_all = PlanItem.objects.filter(user=user, status=PlanItem.STATUS_DONE).count()

    # Oldingi hafta to'liq topshirilganmi
    pws = ws - dt.timedelta(days=7)
    prev_days = [pws + dt.timedelta(days=i) for i in range(7) if is_workday(pws + dt.timedelta(days=i))]
    prev_set = set(qs.filter(date__range=(pws, ws - dt.timedelta(days=1))).values_list("date", flat=True))
    full_prev_week = bool(prev_days) and all(d in prev_set for d in prev_days)

    badges = [
        {"name": "5 kunlik seriya", "desc": "Ketma-ket 5 ish kuni hisobot", "got": cur >= 5},
        {"name": "To'liq hafta", "desc": "O'tgan haftaning barcha kunlari to'ldirilgan", "got": full_prev_week},
        {"name": "Reja ustasi", "desc": "20 ta reja bajarilgan", "got": done_plans_all >= 20},
        {"name": "100 yozuv", "desc": "Jami 100 ta ish yozuvi", "got": total_entries >= 100},
    ]

    return {
        "streak": cur,
        "month_entries": month_entries,
        "month_reported": reported,
        "month_workdays": len(wd),
        "month_pct": round(reported * 100 / len(wd)) if wd else 0,
        "weeks": weeks,
        "status_rows": status_rows,
        "total30": total30,
        "top_projects": top_projects,
        "plan_total": plan_total,
        "plan_done": plan_done,
        "plan_pct": plan_pct,
        "total_entries": total_entries,
        "badges": badges,
    }
