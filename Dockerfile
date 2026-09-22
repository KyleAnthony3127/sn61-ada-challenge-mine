FROM python:3.10-slim-trixie@sha256:31dd4d9529d02d7436659061cb7564cd4733fc90e5e152709a942d53382ec8d0
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock && pip check
COPY src/app.py ./app.py
COPY src/commit/*.js ./commit/
USER 10001:10001
EXPOSE 10002
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 CMD ["python", "-c", "import json, urllib.request; assert json.load(urllib.request.urlopen('http://127.0.0.1:10002/health', timeout=2)) == {'status': 'ok'}"]
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "10002"]
