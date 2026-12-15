# Brew Buddy — fixed setup

## Requirements
- Node.js LTS (18 or 20 recommended)
- Python 3.10+
- Windows PowerShell or a terminal

## 1. Start the backend (Terminal 1)
```powershell
cd .\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
Backend API docs: http://127.0.0.1:8000/docs

A `404 Not Found` at `http://127.0.0.1:8000/` is expected: the API does not define a homepage route.

## 2. Start the frontend (Terminal 2)
```powershell
cd .\frontend
npm install
npm run dev
```
Open http://localhost:3000

## Troubleshooting
If the frontend has stale build output, stop it with Ctrl+C and run:
```powershell
Remove-Item -Recurse -Force .next -ErrorAction SilentlyContinue
npm run dev
```

The frontend uses `NEXT_PUBLIC_API_URL=http://localhost:8000` from `.env.local`.
The app runs in dry-run mode without an Anthropic API key. To enable live Anthropic responses,
set `ANTHROPIC_API_KEY` in the backend terminal before starting Uvicorn.

## Changes in this fixed package
- Pinned React and React DOM to 18.2.0 for a stable pairing with Next.js 14.
- Removed Framer Motion transitions from page/chat unmount paths to avoid animation cleanup conflicts.
- Disabled Recharts bar entrance animations to simplify SVG chart cleanup.
- Kept the dashboard pages, chat, knowledge base, evaluation, analytics, settings, and backend intact.
