FROM python:3.12-slim
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY backend backend
COPY pipelines pipelines
COPY evaluations evaluations
COPY data data
COPY alembic.ini pyproject.toml ./
RUN useradd --create-home peopleops && mkdir -p runtime && chown -R peopleops:peopleops /app
USER peopleops
EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
