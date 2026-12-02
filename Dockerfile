FROM node:20-slim AS frontend
WORKDIR /app/frontend

RUN npm install -g pnpm

COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY frontend/ .

# Remplace vite.config.ts par la version prod avant le build
RUN cp vite.config.prod.ts vite.config.ts && pnpm build

FROM python:3.13-slim
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY database.py excerpt_generator.py populate_ai_pool.py app.py ./
COPY apocryphe.db ./
COPY --from=frontend /app/frontend/dist ./dist

ENV PORT=8080
EXPOSE 8080

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]