FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY manage.py .
COPY config config
COPY hub hub
RUN DJANGO_SECRET_KEY=build-placeholder PGPASSWORD=build-placeholder python manage.py collectstatic --no-input
USER 65532:65532
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--threads", "4", "--timeout", "120", "--access-logfile", "-", "--access-logformat", "%(m)s %(U)s %(s)s %(D)s", "config.wsgi:application"]
