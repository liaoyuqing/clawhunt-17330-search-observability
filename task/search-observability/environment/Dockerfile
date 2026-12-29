# Fixed offline image for searchobs-v0 observability task.
# Build: docker build -t searchobs-env:17330 environment
FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /task
COPY ../ /task/

RUN python3 --version
