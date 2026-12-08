$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
function Run($exe, [string[]]$arguments) { & $exe @arguments; if ($LASTEXITCODE -ne 0) { throw "$exe failed" } }
if (!(Test-Path .venv/Scripts/python.exe)) { Run py @('-3.12','-m','venv','.venv') }
Run .venv/Scripts/python.exe @('-m','pip','install','-r','backend/requirements.txt','-r','backend/requirements-ai.txt')
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
if (!(Test-Path frontend/.env.local)) { Copy-Item frontend/.env.example frontend/.env.local }
Push-Location frontend
try { Run npm @('ci') } finally { Pop-Location }
Write-Host 'Fill local environment files; never commit secrets.'
