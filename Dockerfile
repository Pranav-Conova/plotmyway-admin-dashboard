FROM node:22-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app/api
COPY api/pyproject.toml ./
COPY api/app ./app
RUN pip install --no-cache-dir -e .
COPY --from=web /web/dist /app/web/dist
RUN useradd --system app
USER app
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8001} --proxy-headers --forwarded-allow-ips='*'"]
