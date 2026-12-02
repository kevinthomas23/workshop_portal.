from django.contrib import admin

from .models import Registration, Workshop


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ("title", "speaker_name", "session_date", "venue", "seat_limit", "status")
    list_filter = ("status", "session_date")
    search_fields = ("title", "speaker_name", "venue")
    actions = ["approve_selected", "reject_selected"]

    @admin.action(description="Approve selected workshops")
    def approve_selected(self, request, queryset):
        queryset.update(status=Workshop.Status.APPROVED)

    @admin.action(description="Reject selected workshops")
    def reject_selected(self, request, queryset):
        queryset.update(status=Workshop.Status.REJECTED)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("workshop", "user", "registered_at")
    list_filter = ("workshop",)
