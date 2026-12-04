#!/usr/bin/env bash
set -euo pipefail

python manage.py migrate --noinput
if [[ -n ${WORTHIT_DEMO_USER_PASSWORD:-} || -n ${WORTHIT_DEMO_ADMIN_PASSWORD:-} ]]; then
    python manage.py seed_demo
fi
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --access-logfile -
