from .base import *  # noqa: F403
from .base import SECRET_KEY, env

DEBUG = True
SECRET_KEY = SECRET_KEY or "development-only-key-never-use-in-production-0123456789"
ALLOWED_HOSTS = ["*"]
# Run background tasks in the web process unless a worker is in use.
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)
