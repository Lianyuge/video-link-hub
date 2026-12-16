FROM node:24-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3-venv ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir "yt-dlp[default]==2026.12.12"
WORKDIR /app
COPY app.py index.html ./
ENV VIDEO_CONTAINER=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER node
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD ["/opt/venv/bin/python","-c","import http.client as h; c=h.HTTPConnection('127.0.0.1',8765,timeout=3); c.request('GET','/'); assert c.getresponse().status==200"]
CMD ["/opt/venv/bin/python","app.py"]
