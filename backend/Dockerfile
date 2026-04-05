# Backend Dockerfile — production-ready (gunicorn + uvicorn workers, non-root user)
FROM python:3.11-slim

# Non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chown -R appuser:appuser /app

USER appuser

# Production CMD: gunicorn with uvicorn workers
# In dev, docker-compose overrides this with "uvicorn --reload"
CMD ["gunicorn", "app.main:app", "-w", "2", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
