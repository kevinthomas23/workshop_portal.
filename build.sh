#!/usr/bin/env bash
# Render build script
set -o errexit
pip install -r requirements-prod.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
# Creates the admin only if DJANGO_SUPERUSER_* env vars are set (ignored if it already exists)
python manage.py createsuperuser --no-input || true
