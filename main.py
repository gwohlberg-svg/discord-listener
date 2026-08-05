#!/usr/bin/env python3
"""
FastAPI backend for paper trader dashboard, email delivery & cron jobs
Full-stack deployment to Railway
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import httpx
import sqlite3
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# Configuration
AGENTMAIL_TOKEN = os.getenv("AGENTMAIL_TOKEN", "")
AGENTMAIL_EMAIL = os.getenv("AGENTMAIL_EMAIL", "clawberger@agentmail.to")
DB_PATH = os.getenv("DB_PATH", "/data/paper.db")

# Get absolute path to static directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

# Ensure directories exist
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

app = FastAPI(title="Paper Trader Dashboard API")

# ============ Database ============

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database schema"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            strategy TEXT,
            shares REAL NOT NULL,
            entry_price REAL NOT NULL,
            entry_date TEXT NOT NULL,
            current_price REAL,
            stop_price REAL,
            target_price REAL,
            status TEXT DEFAULT 'OPEN',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

# Initialize DB on startup
init_db()

# ============ Models ============

class Position(BaseModel):
    ticker: str
    strategy: Optional[str] = None
    shares: float
    entry_price: float
    stop_price: float
    target_price: float

class EmailPayload(BaseModel):
    recipient: str
    subject: str
    body: str
    html: Optional[str] = None

class TradeUpdate(BaseModel):
    ticker: str
    action: str
    price: float
    shares: Optional[float] = None

# ============ API Endpoints ============

@app.get("/health")
async def health():
    """Health check"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

@app.get("/api/positions")
async def get_positions():
    """Get all open positions"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM positions WHERE status='OPEN' ORDER BY entry_date DESC")
        positions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return {"positions": positions}
    except Exception as e:
        return {"error": str(e), "positions": []}

@app.post("/api/positions")
async def create_position(position: Position):
    """Create a new position"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO positions 
        (ticker, strategy, shares, entry_price, stop_price, target_price, entry_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (position.ticker, position.strategy, position.shares, position.entry_price, 
          position.stop_price, position.target_price, datetime.now().isoformat()))
    
    conn.commit()
    pos_id = cursor.lastrowid
    conn.close()
    
    return {"id": pos_id, "status": "created"}

@app.delete("/api/positions/{pos_id}")
async def close_position(pos_id: int):
    """Close a position"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE positions SET status='CLOSED', updated_at=? WHERE id=?",
                   (datetime.now().isoformat(), pos_id))
    conn.commit()
    conn.close()
    return {"status": "closed"}

@app.get("/api/stats")
async def get_stats():
    """Get portfolio stats"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) as open_count FROM positions WHERE status='OPEN'")
        open_positions = cursor.fetchone()['open_count']
        
        cursor.execute("SELECT SUM(shares * entry_price) as total_invested FROM positions WHERE status='OPEN'")
        row = cursor.fetchone()
        total_invested = row['total_invested'] or 0 if row else 0
        
        conn.close()
        
        return {
            "open_positions": open_positions,
            "total_invested": round(float(total_invested), 2),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"error": str(e), "open_positions": 0, "total_invested": 0}

@app.post("/api/email/send")
async def send_email(payload: EmailPayload, background_tasks: BackgroundTasks):
    """Send email via AgentMail"""
    if not AGENTMAIL_TOKEN:
        raise HTTPException(status_code=500, detail="AgentMail token not configured")
    
    background_tasks.add_task(_send_email_task, payload.recipient, payload.subject, payload.body, payload.html)
    return {"status": "queued", "recipient": payload.recipient}

async def _send_email_task(recipient: str, subject: str, body: str, html: Optional[str]):
    """Background task to send email"""
    try:
        headers = {
            "Authorization": f"Bearer {AGENTMAIL_TOKEN}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "to": recipient,
            "from": AGENTMAIL_EMAIL,
            "subject": subject,
            "text": body,
        }
        
        if html:
            payload["html"] = html
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.agentmail.to/send",
                json=payload,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
        
        print(f"✓ Email sent to {recipient}: {subject}")
    except Exception as e:
        print(f"✗ Email send failed: {e}")

@app.get("/api/config")
async def get_config():
    """Get public config"""
    return {
        "app_name": "Paper Trader Dashboard",
        "version": "1.0.0"
    }

# ============ Mount static files ============

# Mount static directory for CSS, JS, etc.
if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    print(f"✓ Static files mounted from: {STATIC_DIR}")
else:
    print(f"⚠ Static directory not found: {STATIC_DIR}")

# ============ Serve frontend routes ============

# Serve the dashboard at root
@app.get("/", include_in_schema=False)
async def serve_dashboard():
    """Serve the main dashboard"""
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, media_type="text/html")
    else:
        return {"error": f"index.html not found at {index_path}"}

# ============ Startup/Shutdown ============

@app.on_event("startup")
async def startup():
    print("🚀 Backend starting...")
    print(f"📁 Static dir: {STATIC_DIR}")
    print(f"📁 DB path: {DB_PATH}")
    if os.path.isdir(STATIC_DIR):
        files = os.listdir(STATIC_DIR)
        print(f"📄 Files in static/: {files}")

@app.on_event("shutdown")
async def shutdown():
    print("🛑 Backend stopped")

# ============ Main ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        log_level="info"
    )
