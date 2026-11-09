FROM python:3.11-slim AS base
WORKDIR /app
RUN pip install --no-cache-dir --upgrade pip
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY scripts ./scripts
ARG GIT_COMMIT=unknown
ENV GIT_COMMIT=$GIT_COMMIT
RUN useradd -m app && mkdir -p data && chown -R app:app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS dev
USER root
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
COPY docs ./docs
COPY pyproject.toml .
USER app

FROM base AS nli
USER root
COPY requirements-nli.txt .
RUN pip install --no-cache-dir -r requirements-nli.txt
ARG NLI_MODEL=roberta-large-mnli
ENV NLI_MODEL=$NLI_MODEL NLI_ENABLED=true HF_HOME=/app/data/hf
RUN python -c "from transformers import pipeline; pipeline('text-classification', model='$NLI_MODEL')" \
    && chown -R app:app /app/data
USER app
