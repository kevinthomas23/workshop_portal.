from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import WorkshopForm
from .models import Registration, Workshop


def visible_workshops(user):
    """Approved workshops for everyone; pending/rejected ones only for their proposer and staff."""
    qs = Workshop.objects.select_related("created_by")
    if user.is_authenticated and user.is_staff:
        return qs
    if user.is_authenticated:
        return qs.filter(Q(status=Workshop.Status.APPROVED) | Q(created_by=user))
    return qs.filter(status=Workshop.Status.APPROVED)


def can_modify(user, workshop):
    return user.is_authenticated and (user.is_staff or workshop.created_by_id == user.id)


def require_staff(user):
    if not user.is_staff:
        raise PermissionDenied


def workshop_list(request):
    qs = visible_workshops(request.user).annotate(reg_count=Count("registrations"))
    today = timezone.localdate()

    when = request.GET.get("when", "upcoming")
    if when == "past":
        qs = qs.filter(session_date__lt=today).order_by("-session_date", "-start_time")
    elif when == "all":
        qs = qs.order_by("session_date", "start_time")
    else:
        when = "upcoming"
        qs = qs.filter(session_date__gte=today).order_by("session_date", "start_time")

    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(speaker_name__icontains=q) | Q(venue__icontains=q))

    paginator = Paginator(qs, settings.WORKSHOPS_PER_PAGE)
    page_number = request.GET.get("page", 1)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
        messages.warning(request, "Invalid page number - showing the first page.")
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
        messages.warning(request, f"Page {page_number} does not exist - showing the last page.")

    registered_ids = set()
    if request.user.is_authenticated:
        registered_ids = set(
            Registration.objects.filter(user=request.user, workshop__in=list(page_obj)).values_list("workshop_id", flat=True)
        )

    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "workshops/list.html", {
        "page_obj": page_obj,
        "paginator": paginator,
        "q": q,
        "when": when,
        "query_string": params.urlencode(),
        "registered_ids": registered_ids,
    })


def workshop_detail(request, pk):
    workshop = get_object_or_404(visible_workshops(request.user).annotate(reg_count=Count("registrations")), pk=pk)
    modify = can_modify(request.user, workshop)
    is_registered = (
        request.user.is_authenticated
        and Registration.objects.filter(workshop=workshop, user=request.user).exists()
    )
    registrations = workshop.registrations.select_related("user").order_by("registered_at") if modify else None
    return render(request, "workshops/detail.html", {
        "workshop": workshop,
        "can_modify": modify,
        "is_registered": is_registered,
        "registrations": registrations,
    })


@login_required
def workshop_create(request):
    form = WorkshopForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        workshop = form.save(commit=False)
        workshop.created_by = request.user
        workshop.status = Workshop.Status.APPROVED if request.user.is_staff else Workshop.Status.PENDING
        workshop.save()
        if workshop.status == Workshop.Status.PENDING:
            messages.success(request, "Proposal submitted! A coordinator will review it. Track it under 'My Proposals'.")
            return redirect("workshops:my_proposals")
        messages.success(request, "Workshop created and published.")
        return redirect(workshop)
    return render(request, "workshops/form.html", {"form": form, "heading": "Propose a Workshop", "is_new": True})


@login_required
def workshop_update(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    if not can_modify(request.user, workshop):
        raise PermissionDenied
    form = WorkshopForm(request.POST or None, instance=workshop)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if obj.status == Workshop.Status.REJECTED and not request.user.is_staff:
            obj.status = Workshop.Status.PENDING
            messages.info(request, "Your updated proposal was sent back to the coordinators for review.")
        obj.save()
        messages.success(request, "Workshop updated.")
        return redirect(obj)
    return render(request, "workshops/form.html", {"form": form, "heading": "Edit Workshop", "workshop": workshop, "is_new": False})


@login_required
def workshop_delete(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    if not can_modify(request.user, workshop):
        raise PermissionDenied
    if request.method == "POST":
        title = workshop.title
        workshop.delete()
        messages.success(request, f'Workshop "{title}" deleted.')
        return redirect("workshops:list")
    return render(request, "workshops/confirm_delete.html", {"workshop": workshop})


# ---------------- approval workflow (coordinators / staff) ----------------

@login_required
def pending_proposals(request):
    require_staff(request.user)
    proposals = Workshop.objects.filter(status=Workshop.Status.PENDING).select_related("created_by").order_by("created_at")
    return render(request, "workshops/pending.html", {"proposals": proposals})


def _back(request, workshop):
    return redirect("workshops:pending") if request.POST.get("from_queue") else redirect(workshop)


@login_required
@require_POST
def workshop_approve(request, pk):
    require_staff(request.user)
    workshop = get_object_or_404(Workshop, pk=pk)
    workshop.status = Workshop.Status.APPROVED
    workshop.save(update_fields=["status", "updated_at"])
    messages.success(request, f'"{workshop.title}" approved. It is now visible to everyone and open for registration.')
    return _back(request, workshop)


@login_required
@require_POST
def workshop_reject(request, pk):
    require_staff(request.user)
    workshop = get_object_or_404(Workshop, pk=pk)
    workshop.status = Workshop.Status.REJECTED
    workshop.save(update_fields=["status", "updated_at"])
    messages.warning(request, f'"{workshop.title}" rejected. The proposer can edit and resubmit it.')
    return _back(request, workshop)


@login_required
def my_proposals(request):
    proposals = (
        Workshop.objects.filter(created_by=request.user)
        .annotate(reg_count=Count("registrations"))
        .order_by("-created_at")
    )
    return render(request, "workshops/my_proposals.html", {"proposals": proposals})


# ---------------- student registration ----------------

@login_required
@require_POST
def workshop_register(request, pk):
    with transaction.atomic():
        workshop = get_object_or_404(Workshop.objects.select_for_update(), pk=pk, status=Workshop.Status.APPROVED)
        if not workshop.is_upcoming:
            messages.error(request, "Registration is closed: this session has already taken place.")
        elif workshop.registrations.filter(user=request.user).exists():
            messages.info(request, "You are already registered for this workshop.")
        elif workshop.is_full:
            messages.error(request, "Sorry, this workshop is full.")
        else:
            Registration.objects.create(workshop=workshop, user=request.user)
            messages.success(request, f'You are registered for "{workshop.title}". See you there!')
    return redirect(workshop)


@login_required
@require_POST
def workshop_unregister(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    deleted, _ = Registration.objects.filter(workshop=workshop, user=request.user).delete()
    if deleted:
        messages.success(request, "Your registration was cancelled.")
    else:
        messages.info(request, "You were not registered for this workshop.")
    if request.POST.get("from_list"):
        return redirect("workshops:my_registrations")
    return redirect(workshop)


@login_required
def my_registrations(request):
    regs = (
        Registration.objects.filter(user=request.user)
        .select_related("workshop")
        .order_by("workshop__session_date", "workshop__start_time")
    )
    return render(request, "workshops/my_registrations.html", {"registrations": regs, "today": timezone.localdate()})
