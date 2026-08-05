#!/usr/bin/env python3
"""
FastAPI backend for paper trader email delivery & cron jobs
Deployed to Railway, triggered by schedule or webhook
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
import httpx
import os
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime

load_dotenv()

app = FastAPI(title="Paper Trader Backend")

# Configuration (from env vars or secrets)
AGENTMAIL_TOKEN = os.getenv("AGENTMAIL_TOKEN", "")
AGENTMAIL_EMAIL = os.getenv("AGENTMAIL_EMAIL", "clawberger@agentmail.to")
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK", "")
PAPER_TRADER_DB = os.getenv("PAPER_TRADER_DB", "")

# Initialize scheduler
scheduler = BackgroundScheduler()

# ============ Models ============

class EmailPayload(BaseModel):
    recipient: str
    subject: str
    body: str
    html: Optional[str] = None

class TradeUpdate(BaseModel):
    ticker: str
    action: str  # "open", "close", "update"
    price: float
    shares: Optional[int] = None

# ============ API Endpoints ============

@app.get("/health")
async def health():
    """Health check for Railway deployment"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

@app.post("/email/send")
async def send_email(payload: EmailPayload, background_tasks: BackgroundTasks):
    """
    Send email via AgentMail API
    """
    if not AGENTMAIL_TOKEN:
        raise HTTPException(status_code=500, detail="AgentMail token not configured")
    
    background_tasks.add_task(
        _send_email_task,
        payload.recipient,
        payload.subject,
        payload.body,
        payload.html
    )
    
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

@app.post("/trades/update")
async def update_trade(update: TradeUpdate):
    """
    Webhook for trade updates (manual or from paper trader)
    """
    return {
        "status": "recorded",
        "ticker": update.ticker,
        "action": update.action
    }

@app.get("/trades/status")
async def get_trades_status():
    """
    Get current open positions & P&L summary
    """
    # TODO: Query paper.db and return summary
    return {
        "open_positions": 0,
        "total_pnl": 0,
        "timestamp": datetime.now().isoformat()
    }

# ============ Scheduled Jobs ============

async def daily_email_digest():
    """
    Run daily at 7 AM MDT - send portfolio summary email
    """
    print(f"[{datetime.now()}] Running daily digest...")
    # TODO: Generate digest from paper.db
    # TODO: Send via send_email()

async def weekly_analysis():
    """
    Run Friday at 7 AM MDT - send trade analysis
    """
    print(f"[{datetime.now()}] Running weekly analysis...")
    # TODO: Run trade_analyzer.py
    # TODO: Send results via email

def start_scheduler():
    """Initialize background scheduler with cron jobs"""
    # TODO: Configure actual cron times from Railway env
    # scheduler.add_job(daily_email_digest, 'cron', hour=7, minute=0, timezone='America/Edmonton')
    # scheduler.add_job(weekly_analysis, 'cron', day_of_week=4, hour=7, minute=0, timezone='America/Edmonton')
    # scheduler.start()
    print("Scheduler configured (jobs commented until Railway secrets are set)")

# ============ Startup/Shutdown ============

@app.on_event("startup")
async def startup():
    print("Backend starting...")
    start_scheduler()

@app.on_event("shutdown")
async def shutdown():
    if scheduler.running:
        scheduler.shutdown()
    print("Backend stopped")

# ============ Main ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        log_level="info"
    )
