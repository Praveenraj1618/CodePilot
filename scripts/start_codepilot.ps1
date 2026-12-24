$ErrorActionPreference = "Stop"

Write-Host "== CodePilot first-review launcher ==" -ForegroundColor Cyan

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker CLI was not found. Install Docker Desktop and reopen PowerShell."
}

docker info *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Desktop is not running. Start Docker Desktop and rerun this script."
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Add your LLM_API_KEY for model-backed actions." -ForegroundColor Yellow
}

Write-Host "Installing backend requirements..." -ForegroundColor Cyan
python -m pip install -r backend/requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }

Write-Host "Building the restricted test sandbox..." -ForegroundColor Cyan
docker build -t codepilot-sandbox:py310 -f docker/sandbox/Dockerfile .
if ($LASTEXITCODE -ne 0) { throw "Sandbox image build failed." }

Write-Host "Starting CodePilot at http://127.0.0.1:8000/" -ForegroundColor Green
Write-Host "OpenAPI docs: http://127.0.0.1:8000/docs"
python -m uvicorn app.main:app --reload --app-dir backend
