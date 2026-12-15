FROM python:3.13-slim
WORKDIR /backend
COPY pyproject.toml alembic.ini ./
COPY app app
COPY alembic alembic
RUN pip install --no-cache-dir .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
