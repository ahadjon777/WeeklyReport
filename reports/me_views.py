"""Xodimning shaxsiy sahifalari: reja, statistika, sozlamalar."""
import datetime as dt
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .agent_pack import agent_available
from .forms import PlanItemForm, ProfileForm
from .me_services import next_workday, personal_stats, prev_workday, recent_projects
from .models import PlanItem, WorkEntry
from .periods import get_range

PLAN_AHEAD_DAYS = 60


def _parse(value, default):
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        return default


def _back(request, fallback_date=None):
    nxt = request.POST.get("next") or ""
    if nxt == "entries":
        return redirect("my_entries")
    url = reverse("plan")
    if fallback_date:
        url += "?" + urlencode({"date": fallback_date.isoformat()})
    return redirect(url)


@login_required
def plan(request):
    today = timezone.localdate()
    day = _parse(request.GET.get("date"), today)
    day = min(day, today + dt.timedelta(days=PLAN_AHEAD_DAYS))
    can_edit = day >= today

    if request.method == "POST":
        if not can_edit:
            messages.error(request, "O'tgan kunlarga reja qo'shib bo'lmaydi.")
            return redirect(f"{request.path}?date={day.isoformat()}")
        form = PlanItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.user = request.user
            item.date = day
            item.save()
            messages.success(request, "Reja qo'shildi.")
            return redirect(f"{request.path}?date={day.isoformat()}")
    else:
        form = PlanItemForm()

    items = list(PlanItem.objects.filter(user=request.user, date=day))
    overdue = PlanItem.objects.filter(
        user=request.user, status=PlanItem.STATUS_PLANNED, date__lt=today
    ).count()

    ws, we, week_label = get_range("week", day)
    rows = (
        PlanItem.objects.filter(user=request.user, date__range=(ws, we))
        .values("date")
        .annotate(n=Count("id"), done=Count("id", filter=Q(status=PlanItem.STATUS_DONE)))
    )
    rmap = {r["date"]: r for r in rows}
    strip = []
    for i in range(7):
        d = ws + dt.timedelta(days=i)
        r = rmap.get(d)
        strip.append(
            {
                "date": d,
                "n": r["n"] if r else 0,
                "done": r["done"] if r else 0,
                "current": d == day,
                "today": d == today,
                "off": d.weekday() not in settings.WORK_DAYS,
            }
        )
    week_n = sum(x["n"] for x in strip)
    week_done = sum(x["done"] for x in strip)

    return render(
        request,
        "reports/plan.html",
        {
            "day": day,
            "today": today,
            "is_today": day == today,
            "can_edit": can_edit,
            "items": items,
            "left": sum(1 for i in items if i.status == PlanItem.STATUS_PLANNED),
            "form": form,
            "overdue": overdue,
            "strip": strip,
            "week_label": week_label,
            "week_n": week_n,
            "week_done": week_done,
            "week_pct": round(week_done * 100 / week_n) if week_n else 0,
            "prev_week": ws - dt.timedelta(days=7),
            "next_week": we + dt.timedelta(days=1),
            "tomorrow": next_workday(today),
            "projects": recent_projects(request.user),
        },
    )


@login_required
@require_POST
def plan_done(request, pk):
    item = get_object_or_404(PlanItem, pk=pk, user=request.user)
    today = timezone.localdate()
    if item.status != PlanItem.STATUS_DONE:
        entry = WorkEntry.objects.create(
            user=request.user,
            date=today,
            description=item.text,
            project=item.project,
            status=WorkEntry.STATUS_DONE,
        )
        item.status = PlanItem.STATUS_DONE
        item.entry = entry
        item.save(update_fields=["status", "entry"])
        messages.success(request, "Bajarildi: hisobotga yozuv qo'shildi.")
    return _back(request, item.date)


@login_required
@require_POST
def plan_undo(request, pk):
    item = get_object_or_404(PlanItem, pk=pk, user=request.user)
    if item.status == PlanItem.STATUS_DONE:
        if item.entry_id:
            item.entry.delete()
        item.status = PlanItem.STATUS_PLANNED
        item.entry = None
        item.save(update_fields=["status", "entry"])
    return _back(request, item.date)


@login_required
@require_POST
def plan_move(request, pk):
    item = get_object_or_404(PlanItem, pk=pk, user=request.user, status=PlanItem.STATUS_PLANNED)
    today = timezone.localdate()
    to = request.POST.get("to")
    item.date = today if to == "today" else next_workday(max(item.date, today))
    item.save(update_fields=["date"])
    return _back(request, item.date)


@login_required
@require_POST
def plan_move_overdue(request):
    today = timezone.localdate()
    n = PlanItem.objects.filter(
        user=request.user, status=PlanItem.STATUS_PLANNED, date__lt=today
    ).update(date=today)
    if n:
        messages.success(request, f"{n} ta bajarilmagan reja bugunga ko'chirildi.")
    return redirect(f"{reverse('plan')}?date={today.isoformat()}")


@login_required
@require_POST
def plan_delete(request, pk):
    item = get_object_or_404(PlanItem, pk=pk, user=request.user)
    d = item.date
    item.delete()
    return _back(request, d)


# ------------------------------------------------ Tezkor kiritish yordamchilari

@login_required
@require_POST
def entry_copy(request, pk):
    """Yozuvni bugunga nusxalash (davom etayotgan ish uchun)."""
    src = get_object_or_404(WorkEntry, pk=pk, user=request.user)
    today = timezone.localdate()
    WorkEntry.objects.create(
        user=request.user,
        date=today,
        description=src.description,
        project=src.project,
        status=WorkEntry.STATUS_PROGRESS,
    )
    messages.success(request, "Yozuv bugunga nusxalandi.")
    return redirect("my_entries")


@login_required
@require_POST
def carry_over(request):
    """Oldingi ish kunidagi tugallanmagan (jarayonda / to'siq) ishlarni bugunga olish."""
    today = timezone.localdate()
    prev = prev_workday(today)
    have = set(
        WorkEntry.objects.filter(user=request.user, date=today).values_list("description", flat=True)
    )
    n = 0
    for e in WorkEntry.objects.filter(
        user=request.user,
        date=prev,
        status__in=[WorkEntry.STATUS_PROGRESS, WorkEntry.STATUS_BLOCKED],
    ):
        if e.description in have:
            continue
        WorkEntry.objects.create(
            user=request.user,
            date=today,
            description=e.description,
            project=e.project,
            status=WorkEntry.STATUS_PROGRESS,
        )
        n += 1
    if n:
        messages.success(request, f"Kechagi tugallanmagan {n} ta ish bugunga olindi.")
    else:
        messages.info(request, "Olinadigan tugallanmagan ish yo'q.")
    return redirect("my_entries")


# ------------------------------------------------ Statistika va sozlamalar

@login_required
def stats(request):
    return render(request, "reports/stats.html", {"s": personal_stats(request.user)})


@login_required
def profile_settings(request):
    user = request.user
    profile = user.profile
    pf = ProfileForm(
        initial={
            "last_name": user.last_name,
            "first_name": user.first_name,
            "remind": profile.remind,
        }
    )
    pw = PasswordChangeForm(user)

    if request.method == "POST":
        if request.POST.get("action") == "password":
            pw = PasswordChangeForm(user, request.POST)
            if pw.is_valid():
                pw.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Parol o'zgartirildi.")
                return redirect("settings")
        else:
            pf = ProfileForm(request.POST)
            if pf.is_valid():
                d = pf.cleaned_data
                user.last_name = d["last_name"].strip()
                user.first_name = d["first_name"].strip()
                user.save(update_fields=["first_name", "last_name"])
                profile.remind = d["remind"]
                profile.save(update_fields=["remind"])
                messages.success(request, "Sozlamalar saqlandi.")
                return redirect("settings")

    seen = profile.agent_seen
    agent_active = bool(seen and timezone.now() - seen < dt.timedelta(minutes=10))
    return render(
        request,
        "reports/settings.html",
        {"pf": pf, "pw": pw, "profile": profile, "agent_active": agent_active, "agent_available": agent_available()},
    )
