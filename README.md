# Flask App

This is a minimal Flask application organized with `src` and `test` folders.

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```powershell
python src\app.py
```

The application listens on port `29292`.

## Features

- `/` shows the stock watch list and afternoon work companies.
- `/api/stocks` returns the default stock watch list as JSON.
- `/api/afternoon-companies` returns afternoon work companies as JSON.

## Test

```powershell
pytest
```
