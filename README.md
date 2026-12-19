# DisasterAid AI

Hackathon-ready simulated disaster recovery resource planning platform for HACKDAY 2.0 (DIS05).

> **SIMULATED DATA:** This application is a planning simulation. It is not a real-time emergency response or navigation system.

## Features

- React/Vite operations dashboard with Recharts
- FastAPI REST APIs and SQLite persistence
- Resource inventory and affected-area CRUD
- Random Forest demand forecasting with 7-day gap calculations
- Shortage alerts, severity statuses, and review workflow
- Analytics and CSV export
- Responsive desktop/mobile UI

## Setup

```powershell
cd C:\Users\omjee\Documents\Devengers
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r backend\\requirements.txt

cd frontend
npm install
cd ..
```

## Initialize and train

The database and fictional sample data are initialized automatically when the backend starts.

```powershell
.\\.venv\\Scripts\\python.exe -c "from backend.seed import seed_database; seed_database()"
.\\.venv\\Scripts\\python.exe -m ml.train_model
```

## Run

Backend:

```powershell
.\\.venv\\Scripts\\python.exe -m uvicorn backend.main:app --reload --port 8000
```

Frontend (new terminal):

```powershell
cd C:\Users\omjee\Documents\Devengers\frontend
npm run dev
```

Open `http://localhost:5173` and sign in with any username/password. This is deliberately a simulated login.

API documentation: `http://localhost:8000/docs`

For GitHub Pages + Render Free + Neon Free deployment, data migration, provider limitations, and verification steps, see [FREE_DEPLOYMENT.md](./FREE_DEPLOYMENT.md).
