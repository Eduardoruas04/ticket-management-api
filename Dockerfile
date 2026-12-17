FROM python:3.12-slim
RUN python -m pip install --no-cache-dir --upgrade pip
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/home/app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 app && mkdir data && chown app data
COPY . .
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=120s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=4)"
CMD ["sh","-c","alembic upgrade head && exec uvicorn api.main:app --host 0.0.0.0 --no-access-log"]
