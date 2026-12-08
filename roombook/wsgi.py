"""
WSGI config for roombook project.

It exposes the WSGI callable as a module-level variable named ``application``.
"""

import os
import threading

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "roombook.settings")

_raw_application = get_wsgi_application()
_bootstrap_lock = threading.Lock()
_db_ready = False


def _ensure_postgres_ready():
    """Run initial migrations and demo seed once on Vercel when Postgres is empty."""
    global _db_ready
    if _db_ready or not (
        os.environ.get("VERCEL")
        and (os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL"))
    ):
        return

    with _bootstrap_lock:
        if _db_ready:
            return

        from django.contrib.auth import get_user_model
        from django.core.management import call_command
        from django.db import OperationalError, ProgrammingError, close_old_connections

        User = get_user_model()
        try:
            if User.objects.exists():
                _db_ready = True
                return
        except (ProgrammingError, OperationalError):
            close_old_connections()

        call_command("migrate", interactive=False, verbosity=1)
        if not User.objects.exists():
            call_command("seed", verbosity=1)
        _db_ready = True


def application(environ, start_response):
    _ensure_postgres_ready()
    return _raw_application(environ, start_response)


app = application
