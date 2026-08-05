FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .
COPY static/ ./static/

# Create data directory for persistent database
RUN mkdir -p /data

# Railway will set PORT env var automatically
EXPOSE 8000

# Start FastAPI server
CMD ["python", "-u", "main.py"]
