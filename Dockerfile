FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .

# Railway will set PORT env var automatically
EXPOSE 8000

# Start FastAPI server
CMD ["python", "main.py"]
