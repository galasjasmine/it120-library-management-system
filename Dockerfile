# ---------------------------------------------------------------------------
# Library Management System - web application image
# Build:  docker build -t library-web:1.0 .
# ---------------------------------------------------------------------------

# 1. Base image: official slim Python image (small Debian with Python 3.12)
FROM python:3.12-slim

# 2. Python settings: no .pyc files, unbuffered logs (so `docker logs` shows output immediately)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FLASK_APP=wsgi

# 3. Working directory inside the container
WORKDIR /app

# 4. Install dependencies first. This layer is cached and only rebuilt
#    when requirements.txt changes, which makes rebuilds much faster.
COPY requirements.txt .
RUN pip install -r requirements.txt

# 5. Copy the application source code
COPY . .

# 6. Fix Windows line endings in the start script, make it executable,
#    and create an unprivileged user so the app does not run as root.
RUN sed -i 's/\r$//' docker-entrypoint.sh \
    && chmod +x docker-entrypoint.sh \
    && useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

# 7. Document the port the app listens on (published with -p / ports:)
EXPOSE 8000

# 8. Docker checks this URL every 30s; the container shows (healthy)/(unhealthy) in `docker ps`
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health', timeout=4).status == 200 else 1)"

# 9. Start-up: the entrypoint prepares the database, then runs CMD (Gunicorn web server)
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]
