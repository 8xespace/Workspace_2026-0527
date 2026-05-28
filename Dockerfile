FROM python:3.12-slim

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

COPY src ./src

RUN useradd --create-home --shell /usr/sbin/nologin appuser
USER appuser

EXPOSE 29292

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:29292/health', timeout=2).read()"

CMD ["gunicorn", "--bind", "0.0.0.0:29292", "src.app:app"]
