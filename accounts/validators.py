import os

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_image_extension(file):
    ext = os.path.splitext(file.name)[1].lower().lstrip(".")
    allowed = settings.ALLOWED_IMAGE_EXTENSIONS
    if ext not in allowed:
        raise ValidationError(
            f"Unsupported file type '.{ext}'. Allowed types: {', '.join(e.upper() for e in allowed)}."
        )


def validate_image_size(file):
    max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
    if file.size > max_bytes:
        raise ValidationError(
            f"Image is too large ({file.size / 1024 / 1024:.1f} MB). Maximum allowed size is {settings.MAX_IMAGE_SIZE_MB} MB."
        )
