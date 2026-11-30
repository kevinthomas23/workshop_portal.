from django.contrib import admin

from .models import Workshop


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ("title", "speaker_name", "session_date", "venue", "seat_limit", "status")
    list_filter = ("status", "session_date")
    search_fields = ("title", "speaker_name", "venue")
    actions = ["approve_selected"]

    @admin.action(description="Approve selected workshops")
    def approve_selected(self, request, queryset):
        queryset.update(status=Workshop.Status.APPROVED)
