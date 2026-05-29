# Flask App

This is a minimal Flask application organized with `src` and `test` folders.

## Version

004 - Added CPU stress-test controls, overlay release flow, stress-test APIs,
and related tests.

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
docker run --rm -p 29292:29292 -e AWS_EC2_METADATA_DISABLED=true flask-stock-watch:local
```

Or use Docker Compose:

```powershell
docker compose up --build
```

If you use a local AWS profile, mount it into the container without copying keys
into the image:

```powershell
$env:AWS_PROFILE="default"
docker compose -f docker-compose.yml -f docker-compose.aws-profile.yml up --build
```

Then open `http://localhost:29292`.

Check container health:

```powershell
docker compose ps
```

## Features

- `/` shows the stock watch list and afternoon work companies.
- `/photos` uploads, browses, previews, and downloads photos stored in AWS S3.
- `/api/photos` returns the S3 photo list as JSON.
- `/api/stocks` returns the default stock watch list as JSON.
- `/api/afternoon-companies` returns afternoon work companies as JSON.

## AWS S3 configuration

Photo uploads use the `ckc101-024` bucket in the `ap-east-2` region with the
`https://s3.ap-east-2.amazonaws.com` endpoint.

Do not put AWS access keys in the source code, Dockerfile, or Compose file. The
application uses the standard AWS credential provider chain, so provide access
with an IAM role, `AWS_PROFILE`, or runtime environment variables managed by the
deployment platform.

For local runs without AWS credentials, set `AWS_EC2_METADATA_DISABLED=true` so
the SDK does not wait for EC2 instance metadata.

For a direct Docker run with a local AWS profile on Windows:

```powershell
docker run --rm -p 29292:29292 `
  -e AWS_PROFILE=default `
  -e AWS_SDK_LOAD_CONFIG=1 `
  -e AWS_EC2_METADATA_DISABLED=true `
  -v "$env:USERPROFILE\.aws:/home/appuser/.aws:ro" `
  flask-stock-watch:local
```

Required S3 permissions for the runtime identity:

```text
s3:ListBucket on arn:aws:s3:::ckc101-024
s3:GetObject on arn:aws:s3:::ckc101-024/photos/*
s3:PutObject on arn:aws:s3:::ckc101-024/photos/*
s3:DeleteObject on arn:aws:s3:::ckc101-024/photos/*
```

## Test

```powershell
pytest
```

Inside Docker, the app runs with Gunicorn and listens on `0.0.0.0:29292`.
