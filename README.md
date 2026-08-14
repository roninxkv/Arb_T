# Quant Research Workstation

Personal statistical arbitrage / relative value / derivatives research,
backtesting, and paper-trading tool. See `PROJECT_SPEC.md`,
`ARCHITECTURE.md`, `ROADMAP.md`, and `CLAUDE.md` before making changes.

## Quick Start

### 1. Database
```
docker compose up -d db
```

### 2. Backend
```
cd backend
pip install -r requirements.txt --break-system-packages   # or use a venv
cp ../.env.example .env      # defaults work out of the box (mock provider)
alembic upgrade head
uvicorn app.main:app --reload
```
Backend runs at `http://localhost:8000` (`/api/health` to check).

### 3. Frontend
```
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:3000`.

By default `MARKET_DATA_PROVIDER=mock`, so the whole stack runs with **no
API keys** using deterministic synthetic price data — real providers
(Alpaca, etc.) are opt-in via `.env`.

## Tests
```
cd backend && pytest
```
