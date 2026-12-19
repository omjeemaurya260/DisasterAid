# Free Deployment Guide — DisasterAid AI

This deploys the existing frontend to GitHub Pages, the FastAPI backend to Render Free, and persistent PostgreSQL to Neon Free. It uses no paid plans, trials, paid APIs, or paid databases. Neon explicitly documents that its Free plan requires no credit card; Render documents Free instances but does not promise that every account signup flow is no-card. If Render asks you to add a payment method, stop and do not proceed unless you have independently confirmed it is optional.

**Free-tier fit and trade-offs (checked 20 Dec 2026):**

- **GitHub Pages:** free for public repositories. Static hosting is suitable for the Vite frontend.
- **Render Free Web Service:** supports Python/FastAPI and provides a dynamic `$PORT`. Free services spin down after 15 minutes idle and may take about one minute to wake. The filesystem is ephemeral, so it must not store the database.
- **Neon Free PostgreSQL:** durable managed data storage; its current free plan has no expiration and requires no credit card. Current limits include 1 GB per project, 100 compute-hours per month, and compute scales to zero after 5 minutes idle.
- **Do not use Render Free Postgres for long-term data:** the current free database expires after 30 days. Do not use SQLite on Render for deployed data; its local filesystem is discarded on restarts, deploys, and spin-down.

Free tiers and provider policies can change. Recheck the provider links below before creating services. If a provider asks you to add a payment method, upgrade, or start a paid trial, stop rather than accept.

## 1. Prepare and preserve local data

Work from the project root and ensure the local app/test changes are saved. The local database is intentionally ignored by Git.

```powershell
cd C:\Users\omjee\Documents\Devengers
if (-not (Test-Path .venv)) { python -m venv .venv }
if (Test-Path backend\disaster.db) { Copy-Item backend\disaster.db "$env:TEMP\disaster.db.backup" }
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

The migration command below **copies** data and never drops or overwrites source data. It refuses to import into a target with existing rows. Run it before the backend is first deployed, so the app's sample-data initializer has not populated the remote database.

## 2. Create the durable free database

1. Sign up for [Neon](https://neon.com/) and create a project on its **Free** plan; choose a region close to the Render service.
2. Do not choose a paid plan or add a payment method.
3. Copy the connection string from the Neon dashboard. Use the pooled connection string if offered and ensure it contains `sslmode=require`.
4. In PowerShell, set the connection string only for this terminal (replace the placeholder; do not commit it):

   ```powershell
   $env:DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require"
   ```

5. If you have an existing local SQLite database to keep, migrate it now:

   ```powershell
   .venv\Scripts\python.exe -m backend.migrate --source backend\disaster.db
   ```

   The command reports row counts and leaves the SQLite source intact. If it says the target is non-empty, it stops safely; do not clear the target. For a brand-new project with no local data to import, skip this command. The API initializes simulated starter data at first startup only when the resource table is empty.

6. Clear the shell variable when finished:

   ```powershell
   Remove-Item Env:DATABASE_URL
   ```

## 3. Deploy the API to Render Free

1. In [Render](https://render.com/), create a Blueprint from `omjeemaurya260/DisasterAid` on branch `main`, or create a Web Service from the same repository and use the settings in `render.yaml`.
2. Confirm the service plan is **Free**. The blueprint explicitly sets `plan: free`.
3. Set the service environment variables in Render:
   - `DATABASE_URL`: the Neon connection string above (secret; do not add it to GitHub or source files).
   - `CORS_ORIGINS`: `https://omjeemaurya260.github.io`
4. Keep the configured build/start commands and health-check path:
   - Build: installs Python requirements and trains/saves the Random Forest model from simulated training records.
   - Start: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/api/health`
5. Deploy and wait for the health check to pass. Copy the public service URL, for example `https://disasteraid-api.onrender.com`.

The Render filesystem is not persistent. The model is generated during the build and included in that deploy artifact; durable application records live in Neon. Free Render services can sleep, so the first request after inactivity may take around a minute. Free usage limits may suspend service rather than provide unlimited availability; do not add billing information to work around limits.

## 4. Configure GitHub Pages and deploy the frontend

1. In the GitHub repository, open **Settings → Pages** and set **Build and deployment → Source** to **GitHub Actions**. Changing this setting does not start a deployment by itself.
2. Open **Settings → Secrets and variables → Actions → Variables** and add a repository variable:
   - Name: `VITE_API_BASE_URL`
   - Value: your Render API base URL, such as `https://disasteraid-api.onrender.com` (no trailing slash and no `/api` suffix).
3. After changing the Pages source, use **Actions → Deploy frontend to GitHub Pages → Run workflow** (or push a commit to `main`) to publish the frontend.
4. Once Actions completes, open:
   - Frontend: `https://omjeemaurya260.github.io/DisasterAid/`
   - API health: `<your-render-url>/api/health`
   - API docs: `<your-render-url>/docs`

The Vite config uses the repository-specific `/DisasterAid/` base path. React navigation uses hash URLs (for example `/#/inventory`), which work with GitHub Pages without server-side SPA rewrite support. The Actions artifact contains only `frontend/dist`, never the repository root or `README.md`. If `VITE_API_BASE_URL` is unset, the React app still builds but backend requests show the in-app connection error; set the variable to the Render service URL to enable API functionality. Production builds do not fall back to `localhost`.

## 5. Verify the deployed workflow

After the backend reports healthy and the frontend Actions deployment passes:

1. Open the public frontend. The initial sign-in is a **simulated UI**, not production authentication.
2. Confirm the dashboard loads backend-backed data (not browser fixtures).
3. In Inventory, add a uniquely named test resource; refresh and confirm it persists. Then delete the test record.
4. Open Affected Areas and confirm the areas load from the API.
5. In AI Predictions, generate a forecast. Confirm predicted demand, available stock, resource gap, coverage days, and statuses are returned by the trained Random Forest model.
6. Open Shortage Alerts, mark an alert reviewed, refresh, and confirm the review persisted.
7. Export the CSV report and confirm it downloads with `SIMULATED DATA` labels.
8. Check `<your-render-url>/api/health`; it should return `status: ok` and `database: connected`.

If browser API requests fail, verify the `VITE_API_BASE_URL` Actions variable, the Render `DATABASE_URL`/`CORS_ORIGINS`, and that the free Render service has finished waking up. After changing `VITE_API_BASE_URL`, rerun the Pages workflow because Vite embeds it at build time.

## Environment variables

| Variable | Where | Required | Purpose |
|---|---|---:|---|
| `VITE_API_BASE_URL` | GitHub Actions repository variable | Yes | Public FastAPI base URL embedded in the static frontend build |
| `DATABASE_URL` | Render environment; optionally local shell for migration | Yes in production | Neon PostgreSQL URL; local development defaults to `backend/disaster.db` SQLite |
| `CORS_ORIGINS` | Render environment | Yes | Comma-separated allowed browser origins; set to the GitHub Pages origin |
| `PORT` | Provided by Render | Yes | Render-assigned HTTP port; do not hardcode it |
| `PYTHON_VERSION` | Render blueprint | No | Python runtime version used by the backend service |

Never put the database connection string in a `VITE_` variable, frontend file, GitHub Pages variable, or committed file; frontend variables are public.

## Provider documentation

- [Render free services and limitations](https://render.com/docs/free)
- [Neon Free plan limits and quotas](https://neon.com/faqs/free-plan-limits-and-quotas)
- [GitHub Pages with GitHub Actions](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
