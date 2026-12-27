FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements/ requirements/
ARG REQUIREMENTS=prod
RUN pip install --no-cache-dir -r requirements/${REQUIREMENTS}.txt

# Named volumes take their owner from these folders.
RUN useradd --create-home --uid 10001 app && install -d -o app /data/media /data/private
ENV MEDIA_ROOT=/data/media PRIVATE_MEDIA_ROOT=/data/private

COPY . .
USER app
EXPOSE 8000
CMD ["gunicorn", "config.asgi:application", "-k", "uvicorn_worker.UvicornWorker", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
