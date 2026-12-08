param([int]$Port = 8001,[switch]$Reload)

$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

if (!(Test-Path '.venv/Scripts/python.exe')) {
  throw 'Backend virtual environment not found. Run .\scripts\setup.ps1 first.'
}

$listener = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
if ($listener) {
  throw "Port $Port is already in use. Stop the existing backend or run .\scripts\start-backend.ps1 -Port 8010."
}

Write-Host "Starting CrisisMesh API on http://localhost:$Port"
Set-Location .\backend
$args = @('app.main:app','--host','127.0.0.1','--port',"$Port")
if($Reload){$args += '--reload'}
& ..\.venv\Scripts\python.exe -m uvicorn @args
