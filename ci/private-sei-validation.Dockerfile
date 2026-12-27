# This image contains only the trusted test tooling.
# Private SEI source is mounted read-only at runtime, never copied into this image.
FROM python:3.12-slim
RUN pip install --no-cache-dir pytest
WORKDIR /workspace
