# CLAUDE.md

Conventions for working in this repo. Keep this file short.

## What This Is
Personal quant research workstation (stat arb / relative value / vol /
derivatives). Research, backtesting, paper trading only — **never** real
money trades unless a separate live-trading module is explicitly added and
enabled later. See `PROJECT_SPEC.md` / `ARCHITECTURE.md` / `ROADMAP.md`.

## Stack
- Frontend: Next.js (App Router) + TypeScript + React, `lightweight-charts`
- Backend: FastAPI + pandas/numpy/scipy/statsmodels/scikit-learn
- DB: PostgreSQL via SQLAlchemy + Alembic
- No Redis/Kafka/Kubernetes/microservices unless a real need is demonstrated

## Working Rules
- **Don't re-read the whole repo.** Read only files relevant to the current
  task. Use this file + PROJECT_SPEC/ARCHITECTURE/ROADMAP as context instead
  of asking the user to restate architecture.
- **Don't build ahead of the current roadmap phase** without explicit
  instruction. Check ROADMAP.md before starting new scope.
- **Surgical changes.** Don't rewrite working modules. Prefer small diffs.
- **Analytics functions are pure** (`backend/app/analytics/`): no DB/HTTP
  side effects, take/return plain data structures, unit-testable in
  isolation. Route handlers stay thin.
- **All market/news data goes through the provider abstraction**
  (`backend/app/providers/`). Never call a provider SDK directly from
  routes/analytics. Never hardcode or commit API keys — env vars only.
- **Every statistical result** returned to the frontend includes:
  result, interpretation, statistics, significance, warnings, assumptions.
- **Never fabricate data.** Missing data is shown as unavailable, not
  guessed — this applies to code and especially to any AI explanation layer.
- **Run tests after changes** instead of re-reading files to verify
  correctness. Critical quant logic (z-scores, hedge ratios, returns, vol,
  Greeks, P&L, backtest accounting, entry/exit) must have unit tests with
  deterministic fixtures.

## Commands
```
# backend
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload
pytest

# frontend
cd frontend && npm install
npm run dev

# db
docker compose up -d db
```

## When You Finish a Task, Report
- Files changed
- What was implemented
- Tests run (and result)
- Any remaining issue

No lengthy narrative unless asked.
