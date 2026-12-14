# Khudi's stdio server uses only Python's standard library.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app:${PATH}" \
    HOME=/data \
    KHUDI_HOME=/data \
    KHUDI_NO_UPDATE_CHECK=1

RUN useradd --system --create-home --home-dir /data --shell /usr/sbin/nologin khudi
WORKDIR /app
COPY --chmod=755 khudi ./
COPY khudilib/ khudilib/
COPY core/ core/
COPY layers/ layers/
COPY stubs/ stubs/
COPY LICENSE ./

USER khudi
WORKDIR /data
VOLUME ["/data"]
CMD ["khudi", "mcp"]
