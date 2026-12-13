FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so Docker can cache this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the app
COPY check.py sites.txt ./

# Defaults (override at runtime with -e, e.g. -e TIMEOUT=2)
ENV TIMEOUT=5 \
    SITES_FILE=sites.txt \
    RESULTS_FILE=results/history.json \
    PYTHONUNBUFFERED=1

CMD ["python", "check.py"]
