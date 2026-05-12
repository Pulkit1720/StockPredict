# syntax=docker/dockerfile:1
# Reflex production image: Python backend + Node build for frontend (see https://reflex.dev/docs/hosting/self-hosting/)

FROM python:3.12-slim-bookworm AS runtime

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl unzip nodejs npm \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md rxconfig.py ./
COPY src ./src
COPY stock_predictor ./stock_predictor
COPY assets ./assets

RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir .

ARG API_URL=http://0.0.0.0:8000
ENV REFLEX_ENV=prod
ENV API_URL=${API_URL}
ENV REFLEX_API_URL=${API_URL}

EXPOSE 3000
EXPOSE 8000

CMD ["reflex", "run", "--env", "prod"]
