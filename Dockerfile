FROM node:24-bookworm-slim AS frontend
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY frontend ./frontend
COPY public ./public
COPY functions ./functions
COPY index.html tsconfig.json vite.config.ts ./
RUN npm run build

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV OMNIS_SERVE_FRONTEND=true
WORKDIR /app
COPY backend/requirements.lock.txt /app/requirements.lock.txt
RUN pip install --no-cache-dir -r /app/requirements.lock.txt && useradd --create-home --uid 10001 omnis
COPY backend /app/backend
COPY fixtures /app/fixtures
COPY runner /app/runner
COPY scripts/daytona_execute.py /app/scripts/daytona_execute.py
COPY scripts/check_polyglot.py /app/scripts/check_polyglot.py
COPY deploy/daytona /app/deploy/daytona
COPY --from=frontend /build/dist /app/dist
RUN mkdir -p /app/.omnis && chown -R omnis:omnis /app/.omnis
USER omnis
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
