FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=18123
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m app
COPY *.py alembic.ini ./
COPY migrations migrations
USER app
EXPOSE 18123
HEALTHCHECK --interval=30s --timeout=5s --start-period=45s CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/api/ready',timeout=4)"
CMD ["sh","-c","alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port \"$PORT\" --no-access-log --timeout-keep-alive 65"]
