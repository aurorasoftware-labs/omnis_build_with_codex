FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.lock.txt /app/requirements.lock.txt
RUN pip install --no-cache-dir -r /app/requirements.lock.txt && useradd --create-home --uid 10001 omnis
COPY backend /app/backend
COPY fixtures /app/fixtures
RUN mkdir -p /app/.omnis && chown -R omnis:omnis /app/.omnis
USER omnis
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
