FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FITCHECK_DATA_DIR=/app/database/data

WORKDIR /app
COPY requirements-ai.txt requirements.txt ./
COPY backend ./backend
COPY frontend ./frontend
RUN pip install --no-cache-dir -r requirements-ai.txt
RUN useradd --create-home --uid 10001 fitcheck \
    && mkdir -p /app/database/data \
    && chown -R fitcheck:fitcheck /app
USER fitcheck
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--app-dir", "/app/backend", "--host", "0.0.0.0", "--port", "8000"]

