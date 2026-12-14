# Used by Glama MCP inspector / TDQS grading to run `khudi mcp` cleanly.
# Local users install Khudi directly via `uv tool install khudi`, `pip`, or a plugin marketplace.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    KHUDI_HOME=/data \
    KHUDI_NO_UPDATE_CHECK=1

WORKDIR /app
COPY . /app

RUN python3 scripts/sync_plugin_bundle.py --wheel-data \
    && pip install --no-cache-dir . \
    && python3 scripts/sync_plugin_bundle.py --clean-wheel-data \
    && cd / \
    && rm -rf /app \
    && useradd --system --home-dir /data --shell /usr/sbin/nologin khudi \
    && mkdir -p /data \
    && chown -R khudi:khudi /data

USER khudi
WORKDIR /data
VOLUME ["/data"]
ENTRYPOINT ["khudi", "mcp"]
