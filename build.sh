#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aromoda_web.settings'); django.setup(); from django.core.management import call_command; from tienda.models import Producto; (print('Tabla Producto vacía: cargando catálogo inicial...') or call_command('cargar_productos')) if not Producto.objects.exists() else print('Catálogo existente detectado: se omite carga inicial.')"

if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_EMAIL:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  python manage.py createsuperuser --noinput || true
fi
