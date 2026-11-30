from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Profile
from .validators import validate_image_extension, validate_image_size

User = get_user_model()


class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Used for workshop notifications.")
    profile_image = forms.ImageField(
        required=False,
        label="Profile photo",
        validators=[validate_image_extension, validate_image_size],
        help_text="JPG, PNG or WEBP, up to 2 MB.",
        widget=forms.ClearableFileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            image = self.cleaned_data.get("profile_image")
            if image:
                profile = user.profile
                profile.image = image
                profile.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    """Lets a user view/replace/remove their photo and update their email."""

    email = forms.EmailField(required=True)

    class Meta:
        model = Profile
        fields = ("image",)
        labels = {"image": "Profile photo"}
        widgets = {"image": forms.ClearableFileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].initial = self.instance.user.email
        self.order_fields(["email", "image"])

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.user_id).exists():
            raise forms.ValidationError("This email is already used by another account.")
        return email

    def save(self, commit=True):
        old_name = Profile.objects.get(pk=self.instance.pk).image.name if self.instance.pk else None
        profile = super().save(commit=False)
        if commit:
            user = profile.user
            user.email = self.cleaned_data["email"]
            user.save(update_fields=["email"])
            profile.save()
            # Delete the previous file from disk when it was replaced or cleared
            if old_name and old_name != (profile.image.name if profile.image else None):
                profile.image.storage.delete(old_name)
        return profile
