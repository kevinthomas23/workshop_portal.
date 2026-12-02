from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import Workshop


class WorkshopForm(forms.ModelForm):
    class Meta:
        model = Workshop
        fields = [
            "title", "speaker_name", "speaker_email", "session_date",
            "start_time", "duration_minutes", "venue", "seat_limit", "description",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Hands-on Django ORM"}),
            "speaker_name": forms.TextInput(attrs={"placeholder": "e.g. Dr. Asha Rao"}),
            "speaker_email": forms.EmailInput(attrs={"placeholder": "speaker@university.edu"}),
            "session_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "duration_minutes": forms.NumberInput(attrs={"min": 30, "max": 480, "step": 15}),
            "venue": forms.TextInput(attrs={"placeholder": "e.g. CS Seminar Hall"}),
            "seat_limit": forms.NumberInput(attrs={"min": 1, "max": 1000}),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "At least 20 characters"}),
        }

    def clean_title(self):
        return self.cleaned_data["title"].strip()

    def clean_seat_limit(self):
        value = self.cleaned_data["seat_limit"]
        if self.instance.pk:
            taken = self.instance.registrations.count()
            if value < taken:
                raise forms.ValidationError(
                    f"{taken} student(s) have already registered, so the seat limit cannot be lower than {taken}."
                )
        return value

    def clean_speaker_name(self):
        name = self.cleaned_data["speaker_name"].strip()
        if len(name) < 3:
            raise forms.ValidationError("Speaker name must be at least 3 characters.")
        if any(ch.isdigit() for ch in name):
            raise forms.ValidationError("Speaker name cannot contain digits.")
        return name

    def clean_session_date(self):
        value = self.cleaned_data["session_date"]
        today = timezone.localdate()
        is_new_or_changed = not self.instance.pk or "session_date" in self.changed_data
        if is_new_or_changed and value < today:
            raise forms.ValidationError("Session date cannot be in the past.")
        if value > today + timedelta(days=365):
            raise forms.ValidationError("Session date must be within the next 12 months.")
        return value
