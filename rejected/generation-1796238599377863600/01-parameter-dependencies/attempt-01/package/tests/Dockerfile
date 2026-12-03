FROM python:3.13.9-slim

LABEL org.opencontainers.image.source="https://github.com/pallets/click" \
      org.opencontainers.image.revision="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1" \
      org.opencontainers.image.licenses="BSD-3-Clause"

RUN apt-get update && apt-get install -y --no-install-recommends less git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ADD upstream.tar /app/
RUN python -m pip install --no-cache-dir -e . pytest==8.4.2 && rm -rf /app/src/click
COPY test.sh test_feature.py verify.py fail_to_pass.json pass_to_pass.json /tests/
RUN chmod +x /tests/test.sh
