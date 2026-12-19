FROM python:3.11-slim

WORKDIR /app

# Leave these two lines untouched so Docker uses the cache!
COPY requirement.txt .
RUN pip install --no-cache-dir --default-timeout=300 --retries=5 -r requirement.txt

# Only downloads openai (takes seconds, not 30 minutes)
RUN pip install --no-cache-dir --default-timeout=300 --retries=5 openai

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]