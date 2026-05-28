# Flask App

This is a minimal Flask application organized with `src` and `test` folders.

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Run

```powershell
python src\app.py
```

The application listens on port `29292`.

## Run with Docker

Build and run the container directly:

```powershell
docker build -t flask-stock-watch:local .
docker run --rm -p 29292:29292 flask-stock-watch:local
```

Or use Docker Compose:

```powershell
docker compose up --build
```

Then open `http://localhost:29292`.

Check container health:

```powershell
docker compose ps
```

## Features

- `/` shows the stock watch list and afternoon work companies.
- `/api/stocks` returns the default stock watch list as JSON.
- `/api/afternoon-companies` returns afternoon work companies as JSON.

## Test

```powershell
pytest
```

Inside Docker, the app runs with Gunicorn and listens on `0.0.0.0:29292`.
