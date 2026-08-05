# Backend Setup: FastAPI + Railway + GitHub

## Step-by-Step Instructions

### Phase 1: GitHub Repository

**1. Create a new GitHub repo** (or use existing)
   - Go to https://github.com/new
   - Name: `discord-listener` (or whatever you prefer)
   - Add `.gitignore` for Python
   - Create repo

**2. Clone locally**
   ```bash
   cd /home/clawberger/projects
   git clone https://github.com/YOUR_USERNAME/discord-listener.git
   cd discord-listener
   ```

**3. Add backend files**
   ```bash
   # Copy the backend folder structure
   mkdir -p backend
   # (main.py, requirements.txt, Dockerfile, railway.json should already exist)
   ```

**4. Add .gitignore**
   ```bash
   echo "*.pyc
__pycache__/
.env
.DS_Store
*.db
*.log
venv/
.vscode/" >> .gitignore
   ```

**5. Push to GitHub**
   ```bash
   git add .
   git commit -m "Initial backend setup"
   git push origin main
   ```

---

### Phase 2: Railway Project

**1. Go to https://railway.app**
   - Sign in with GitHub (authorize Railway)

**2. Create new project**
   - Click "Create New Project"
   - Select "GitHub Repo"
   - Authorize Railway to access your GitHub account
   - Select your `discord-listener` repo
   - Choose branch (usually `main`)
   - Railway will auto-detect the Dockerfile

**3. Configure environment variables**
   - Go to your Railway project → Settings → Variables
   - Add these (you'll provide values):
     ```
     AGENTMAIL_TOKEN=<from secrets/agentmail.json>
     AGENTMAIL_EMAIL=clawberger@agentmail.to
     DISCORD_WEBHOOK=<optional, for notifications>
     PAPER_TRADER_DB=/app/data/paper.db
     PORT=8000
     ```

**4. Set up service**
   - Railway will auto-deploy from your GitHub push
   - Deployment will show logs in real-time
   - Once complete, you'll get a public URL like: `https://discord-listener-prod.railway.app`

**5. Confirm deployment**
   - Visit `https://your-railway-url/health`
   - Should return: `{"status":"ok","timestamp":"..."}`

---

### Phase 3: GitHub Secrets (for future CI/CD)

**1. Go to GitHub repo → Settings → Secrets and variables**
   - Add these (Railway will handle most, but good for CI):
     ```
     AGENTMAIL_TOKEN=<value>
     ```

---

## What You Need to Give Me

1. **GitHub username/email**
2. **AgentMail token** (run: `cat ~/.openclaw/secrets/agentmail.json` and copy the token)
3. **Railway project link** (after you create it, send the project URL or name)

## Once Deployed

- Backend API running at: `https://your-railway-url`
- Endpoints available:
  - `GET /health` - health check
  - `POST /email/send` - send email
  - `POST /trades/update` - record trade updates
  - `GET /trades/status` - get current positions

## Next Steps

After deployment, I'll:
1. Build the email digest generator
2. Set up cron jobs for daily/weekly reports
3. Add database queries for P&L tracking
4. Connect Discord webhooks for notifications
