# Stage 1: Build React + Vite frontend
FROM node:22-alpine AS frontend-build
WORKDIR /frontend

COPY package.json package-lock.json ./
RUN npm ci

COPY index.html vite.config.js ./
COPY src ./src
RUN VITE_USE_MOCK=false npm run build


# Stage 2: FastAPI backend + static SPA runtime
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CARVE_STORAGE_DIR=/app/storage \
    CARVE_STATIC_DIR=/app/static

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/alembic.ini ./alembic.ini
COPY backend/alembic ./alembic
COPY backend/app ./app
COPY backend/engine ./engine
COPY backend/docker-entrypoint.py ./docker-entrypoint.py
COPY --from=frontend-build /frontend/dist /app/static

RUN mkdir -p /app/storage/uploads /app/storage/recovered

EXPOSE 8000

CMD ["python", "docker-entrypoint.py"]
