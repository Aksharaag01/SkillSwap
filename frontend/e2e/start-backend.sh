#!/bin/sh
# Starts the API for the end-to-end tests, on its own database and Redis number.
set -eu
cd "$(dirname "$0")/../../backend"
PYTHON="${PYTHON:-$([ -x .venv/bin/python ] && echo .venv/bin/python || echo python)}"

"$PYTHON" - <<'PY'
import os
from urllib.parse import urlsplit

import psycopg

url = os.environ["DATABASE_URL"]
name = urlsplit(url).path[1:]
with psycopg.connect(url.replace(f"/{name}", "/postgres"), autocommit=True) as connection:
    connection.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
    connection.execute(f'CREATE DATABASE "{name}"')
PY
"$PYTHON" manage.py shell -c "from django.core.cache import cache; cache.clear()"
rm -rf "$EMAIL_DIR"
mkdir -p "$EMAIL_DIR"
"$PYTHON" manage.py migrate --verbosity 0
"$PYTHON" manage.py seed_directory
"$PYTHON" manage.py create_admin "$ADMIN_EMAIL" --name "Test Admin"
exec "$PYTHON" manage.py runserver --noreload 8010
