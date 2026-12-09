FROM python:3.13-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/omnis
RUN apt-get update && apt-get install -y --no-install-recommends docker.io docker-cli docker-buildx iptables ca-certificates && rm -rf /var/lib/apt/lists/*
RUN docker --version && dockerd --version && docker buildx version
COPY backend/requirements.lock.txt /tmp/constraints.txt
COPY deploy/daytona/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt -c /tmp/constraints.txt
COPY backend /opt/omnis/backend
COPY runner /opt/omnis/runner
COPY scripts /opt/omnis/scripts
COPY trusted-manifest.json /opt/omnis/trusted-manifest.json
RUN mkdir -p /opt/omnis/.omnis
ENTRYPOINT ["dockerd"]
