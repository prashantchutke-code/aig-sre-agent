FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Runtime reads the port from EXPOSE
EXPOSE 8080
# Non-secret defaults. Secrets (AIG_API_KEY) are set in the console, not here.
ENV AIG_BASE_URL=https://ai.aiven.io/v1
ENV AIG_MODEL=aiven-model
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
