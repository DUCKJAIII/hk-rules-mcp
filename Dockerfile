FROM python:3.15-slim@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app
WORKDIR /app
COPY requirements.lock pyproject.toml README.md LICENSE server.json roadmap.json ./
COPY server ./server
COPY facts ./facts
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements.lock && useradd -r -u 10001 appuser
USER 10001
EXPOSE 8080
CMD ["python3", "-m", "server.mcp_server", "--host", "0.0.0.0"]
