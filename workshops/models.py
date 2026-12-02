from datetime import datetime, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Workshop(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    title = models.CharField(max_length=150, validators=[MinLengthValidator(5)])
    speaker_name = models.CharField(max_length=100)
    speaker_email = models.EmailField()
    session_date = models.DateField()
    start_time = models.TimeField()
    duration_minutes = models.PositiveSmallIntegerField(
        default=120,
        validators=[MinValueValidator(30), MaxValueValidator(480)],
        help_text="Between 30 and 480 minutes.",
    )
    venue = models.CharField(max_length=150)
    seat_limit = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(1000)],
        help_text="Positive whole number (1 - 1000).",
    )
    description = models.TextField(validators=[MinLengthValidator(20)])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="workshops"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["session_date", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["title", "session_date"],
                name="unique_workshop_title_per_date",
                violation_error_message="A workshop with this title is already scheduled on that date.",
            )
        ]

    def __str__(self):
        return f"{self.title} ({self.session_date})"

    def get_absolute_url(self):
        return reverse("workshops:detail", args=[self.pk])

    def clean(self):
        super().clean()
        if self.session_date and self.start_time and self.duration_minutes:
            start = datetime.combine(self.session_date, self.start_time)
            end = start + timedelta(minutes=self.duration_minutes)
            if end.date() != start.date():
                raise ValidationError(
                    {"duration_minutes": "The workshop must finish on the same day it starts (before midnight)."}
                )

    @property
    def end_time(self):
        start = datetime.combine(self.session_date, self.start_time)
        return (start + timedelta(minutes=self.duration_minutes)).time()

    @property
    def is_upcoming(self):
        return self.session_date >= timezone.localdate()

    @property
    def is_today(self):
        return self.session_date == timezone.localdate()

    @property
    def seats_taken(self):
        # list/detail views annotate reg_count to avoid one query per workshop
        if hasattr(self, "reg_count"):
            return self.reg_count
        return self.registrations.count()

    @property
    def seats_left(self):
        return max(self.seat_limit - self.seats_taken, 0)

    @property
    def is_full(self):
        return self.seats_left == 0

    @property
    def registration_open(self):
        return self.status == self.Status.APPROVED and self.is_upcoming and not self.is_full


class Registration(models.Model):
    """A student's seat booking for a workshop."""

    workshop = models.ForeignKey(Workshop, on_delete=models.CASCADE, related_name="registrations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workshop_registrations")
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-registered_at"]
        constraints = [
            models.UniqueConstraint(fields=["workshop", "user"], name="unique_registration_per_user")
        ]

    def __str__(self):
        return f"{self.user} -> {self.workshop}"
