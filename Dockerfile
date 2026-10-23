# syntax=docker/dockerfile:1
FROM node:22-bookworm-slim AS frontend
WORKDIR /src/UI
COPY UI/package.json UI/package-lock.json ./
RUN npm ci
COPY UI/ ./
COPY docker/prepare-offline-assets.mjs /build/prepare-offline-assets.mjs
RUN npm pack pdfjs-dist@3.1.81 --pack-destination /tmp \
    && mkdir /tmp/pdfjs \
    && tar -xzf /tmp/pdfjs-dist-3.1.81.tgz -C /tmp/pdfjs \
    && node /build/prepare-offline-assets.mjs /src/UI /tmp/pdfjs/package \
    && npm run build

FROM python:3.12-slim-bookworm AS wheels
WORKDIR /build
COPY docker/requirements.lock ./
RUN python -m pip wheel --no-deps --wheel-dir /wheels -r requirements.lock

FROM python:3.12-slim-bookworm AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    ENVIRONMENT=production DEBUG=false HOST=0.0.0.0 PORT=8000 \
    APP_RUNTIME_ROOT=/runtime LOCAL_DATA_DIR=/runtime/data \
    LOCAL_DATABASE_PATH=/runtime/data/windows-classroom.db \
    LOCAL_DATABASE_FILENAME=windows-classroom.db \
    SQLITE_JOURNAL_MODE=WAL SQLITE_BUSY_TIMEOUT_MS=30000 \
    LOCAL_CACHE_DIR=/runtime/data/cache UPLOAD_DIR=/runtime/uploads \
    LOG_DIR=/runtime/logs CACHE_BACKEND=diskcache LOG_LEVEL=INFO \
    FRONTEND_DIST_DIR=/app/frontend FRONTEND_INDEX_PATH=/app/frontend/index.html
WORKDIR /app/backend
COPY docker/requirements.lock /app/requirements.lock
COPY --from=wheels /wheels /wheels
RUN python -m pip install --no-index --no-deps --find-links=/wheels -r /app/requirements.lock \
    && python -m pip check \
    && rm -rf /wheels \
    && groupadd --gid 10001 platform \
    && useradd --uid 10001 --gid 10001 --no-create-home platform \
    && mkdir -p /runtime/data /runtime/uploads /runtime/logs \
    && chown 10001:10001 /runtime/data /runtime/uploads /runtime/logs
COPY project_code/backend/app/ ./app/
COPY project_code/backend/scripts/ ./scripts/
COPY --from=frontend /src/UI/dist/ /app/frontend/
COPY docker/entrypoint.py docker/healthcheck.py /app/docker/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "/app/docker/healthcheck.py"]
ENTRYPOINT ["python", "/app/docker/entrypoint.py"]
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
