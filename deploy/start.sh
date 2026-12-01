#!/bin/sh
set -eu
python manage.py migrate --noinput
python manage.py seed_content
python manage.py collectstatic --noinput
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --threads 2 --timeout 60 --max-requests 1000 --max-requests-jitter 100 --error-logfile -
