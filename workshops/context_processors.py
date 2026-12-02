from .models import Workshop


def pending_count(request):
    """Gives coordinators (staff) the number of proposals waiting for approval, for the navbar badge."""
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and user.is_staff:
        return {"pending_count": Workshop.objects.filter(status=Workshop.Status.PENDING).count()}
    return {}
