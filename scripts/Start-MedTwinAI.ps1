#requires -Version 5.1
[CmdletBinding()]
param(
    [ValidateSet('Workspace','Demo','Stop','Check')][string]$Mode='Workspace',
    [string]$Python,
    [switch]$SmokeTest
)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
function Invoke-MedTwinCompose {
    & docker compose @args
    if ($LASTEXITCODE -ne 0) {throw 'Compose failed. Inspect local service status before retrying.'}
}
function Test-MedTwinEndpoints {
    foreach ($url in 'http://127.0.0.1:8000/health','http://127.0.0.1:3000/') {
        $ready=$false
        for ($i=0;$i -lt 45;$i++) {
            try {
                $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 -Uri $url
                if ($r.StatusCode -eq 200) {$ready=$true;break}
            } catch {Start-Sleep -Seconds 1}
        }
        if (!$ready) {throw "Service unavailable at $url"}
    }
    Write-Output 'Ready at http://localhost:3000 and http://localhost:8000/docs'
}
Push-Location $repo
try {
    if ($SmokeTest -and $Mode -ne 'Demo') {throw 'SmokeTest is for the isolated demo only.'}
    if ($Mode -eq 'Demo') {
        if (!$Python) {$Python=Join-Path $repo '.venv\Scripts\python.exe'}
        if (!(Test-Path -LiteralPath $Python -PathType Leaf)) {throw 'Specify -Python with the demo interpreter path.'}
        & $Python -B -m scripts.v5_local_demo $(if ($SmokeTest) {'smoke'} else {'serve'})
        if ($LASTEXITCODE -ne 0) {throw 'Synthetic demo stopped with an error.'}
    } elseif ($Mode -eq 'Check') {
        Test-MedTwinEndpoints
    } else {
        if (!(Get-Command docker -ErrorAction SilentlyContinue)) {throw 'Docker not installed. Try -Mode Demo for synthetic use.'}
        & docker info --format '{{.ServerVersion}}'
        if ($LASTEXITCODE -ne 0) {throw 'Start the Docker engine first.'}
        Invoke-MedTwinCompose version
        if ($Mode -eq 'Stop') {
            Invoke-MedTwinCompose stop
        } else {
            if (!(Test-Path -LiteralPath .env -PathType Leaf)) {throw 'Configure .env first per docs/V5_INSTALLATION.md.'}
            Invoke-MedTwinCompose config --quiet
            Invoke-MedTwinCompose up -d --wait db
            Invoke-MedTwinCompose run --rm --build --no-deps backend python -m app.migrate
            Invoke-MedTwinCompose up -d --build --wait
            Test-MedTwinEndpoints
        }
    }
} finally {Pop-Location}
