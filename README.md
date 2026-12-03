# FinTrack – Personal Expense Tracker
College DevOps mini-project no. 11. Flask application with transaction CRUD, filtering, income/expense totals and Chart.js visualizations.

## Quick Windows demo (SQLite fallback)
Open PowerShell in this folder:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe app.py
```
Open http://localhost:5000. Charts need internet for Chart.js.

## Required MySQL + Docker demonstration
Install/start Docker Desktop, then run:
```powershell
docker compose up -d --build
docker compose exec web python seed.py
docker compose ps
```
Open http://localhost:5000. Stop with `docker compose down` (data persists). Stop the local Python server before using Docker on the same port.

## GitHub and CI
Create an empty GitHub repository, then run:
```powershell
git init
git add .
git commit -m "Build FinTrack DevOps application"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/fintrack.git
git push -u origin main
```
Replace the remote URL with your own. The Actions workflow runs unit tests, builds the Docker image and checks the MySQL-backed app health endpoint. This is continuous integration, not automatic public deployment.

## Architecture
Browser -> Flask/Gunicorn -> MySQL (Docker Compose); local fallback SQLite. GitHub push -> GitHub Actions -> tests -> Docker build -> Compose health check.

## Deployment (optional)
Deploy the Dockerfile to a container hosting service and configure DB_HOST, DB_USER, DB_PASSWORD, DB_NAME and SECRET_KEY for a reachable MySQL database. No public deployment is configured. This is a single-user classroom demo without authentication or CSRF protection; do not expose real financial data publicly. Demo passwords must be replaced for any deployment.

## Viva
Git tracks source changes; GitHub hosts the repository; Actions automates tests and builds; Docker packages dependencies; Compose coordinates web and database containers; volumes persist MySQL data. Demonstrate adding, editing, filtering and deleting a transaction, then show the workflow and running containers.

## Version 2
Monthly/all-time cash flow, decimal aggregation, category budgets, manually tracked savings goals, transaction search and CSV export, responsive theme. Existing transactions table is unchanged; two tables are created on startup. Local demo only; do not expose publicly with demo credentials. Goal balances are not linked to transactions.
