from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import WorkshopForm
from .models import Workshop


def visible_workshops(user):
    """Approved workshops for everyone; pending ones only for their creator and staff."""
    qs = Workshop.objects.select_related("created_by")
    if user.is_authenticated and user.is_staff:
        return qs
    if user.is_authenticated:
        return qs.filter(Q(status=Workshop.Status.APPROVED) | Q(created_by=user))
    return qs.filter(status=Workshop.Status.APPROVED)


def can_modify(user, workshop):
    return user.is_authenticated and (user.is_staff or workshop.created_by_id == user.id)


def workshop_list(request):
    qs = visible_workshops(request.user)
    today = timezone.localdate()

    when = request.GET.get("when", "upcoming")
    if when == "past":
        qs = qs.filter(session_date__lt=today).order_by("-session_date", "-start_time")
    elif when == "all":
        qs = qs.order_by("session_date", "start_time")
    else:
        when = "upcoming"
        qs = qs.filter(session_date__gte=today)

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

    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "workshops/list.html", {
        "page_obj": page_obj,
        "paginator": paginator,
        "q": q,
        "when": when,
        "query_string": params.urlencode(),
    })


def workshop_detail(request, pk):
    workshop = get_object_or_404(visible_workshops(request.user), pk=pk)
    return render(request, "workshops/detail.html", {
        "workshop": workshop,
        "can_modify": can_modify(request.user, workshop),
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
            messages.success(request, "Proposal submitted! A coordinator will review it shortly.")
        else:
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
        form.save()
        messages.success(request, "Workshop updated.")
        return redirect(workshop)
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


@login_required
@require_POST
def workshop_approve(request, pk):
    if not request.user.is_staff:
        raise PermissionDenied
    workshop = get_object_or_404(Workshop, pk=pk)
    workshop.status = Workshop.Status.APPROVED
    workshop.save(update_fields=["status", "updated_at"])
    messages.success(request, "Workshop approved and published.")
    return redirect(workshop)
