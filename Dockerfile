# Web console of the GOLEM 0D model: the built frontend + the FastAPI service in one image.
#   docker build -t golem-console . && docker run -p 7860:7860 golem-console   ->  http://localhost:7860
# Also the image of the Hugging Face Space (deploy/hf_space.sh): Spaces run it as uid 1000 on port 7860.

FROM node:22-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    GM_MC_MAX=100 WEB_CONCURRENCY=2 PORT=7860
RUN pip install --no-cache-dir numpy scipy fastapi "uvicorn[standard]"
RUN useradd -m -u 1000 app
WORKDIR /app
COPY --chown=app gm/ gm/
COPY --chown=app api/ api/
COPY --chown=app calibrate.py ./
COPY --chown=app data/ data/
COPY --chown=app --from=frontend /src/dist frontend/dist
USER app
EXPOSE 7860
CMD ["sh", "-c", "exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT} --workers ${WEB_CONCURRENCY} --proxy-headers --forwarded-allow-ips='*'"]
