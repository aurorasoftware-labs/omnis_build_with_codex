FROM python:3.13-slim
RUN pip install --no-cache-dir pytest==9.2.0
COPY entrypoint.py /opt/omnis/entrypoint.py
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/workspace:/workspace/src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
WORKDIR /workspace
USER 65534:65534
ENTRYPOINT ["python", "/opt/omnis/entrypoint.py"]
