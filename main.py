#!/usr/bin/env python3
"""
FastAPI backend for paper trader dashboard
Full-stack deployment to Railway
"""

from fastapi import FastAPI
from fastapi.responses import FileResponse
import os
from pathlib import Path

app = FastAPI(title="Paper Trader Dashboard")

# Get paths
BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
INDEX_HTML = STATIC_DIR / "index.html"

print(f"BASE_DIR: {BASE_DIR}")
print(f"STATIC_DIR: {STATIC_DIR}")
print(f"INDEX_HTML exists: {INDEX_HTML.exists()}")

@app.get("/health")
async def health():
    """Health check"""
    return {"status": "ok"}

@app.get("/")
async def root():
    """Serve dashboard"""
    if INDEX_HTML.exists():
        return FileResponse(INDEX_HTML, media_type="text/html")
    return {"error": f"index.html not found at {INDEX_HTML}"}

@app.get("/api/config")
async def config():
    """Get config"""
    return {"version": "1.0.0", "app": "Paper Trader"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    print(f"Starting on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
