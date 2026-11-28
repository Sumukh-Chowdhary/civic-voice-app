# One-command launcher for CivicVoice (Unified Backend + Vue Frontend)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting CivicVoice Unified Backend (http://localhost:5000)..." -ForegroundColor Cyan
$Backend = Start-Process -FilePath "python" -ArgumentList "main.py" -WorkingDirectory (Join-Path $Root "backend") -PassThru

Write-Host "Starting CivicVoice Frontend (http://localhost:5173)..." -ForegroundColor Green
$Frontend = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory (Join-Path $Root "frontend") -PassThru

Write-Host ""
Write-Host "CivicVoice is running!" -ForegroundColor Yellow
Write-Host "  Frontend: http://localhost:5173"
Write-Host "  Backend:  http://localhost:5000/api/health"
Write-Host "Press Ctrl+C to stop both services."
Write-Host ""

try {
    Wait-Process -Id $Backend.Id, $Frontend.Id
} finally {
    if (!$Backend.HasExited) { Stop-Process -Id $Backend.Id -Force -ErrorAction SilentlyContinue }
    if (!$Frontend.HasExited) { Stop-Process -Id $Frontend.Id -Force -ErrorAction SilentlyContinue }
}
