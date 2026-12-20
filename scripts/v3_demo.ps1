# Run from a trusted checkout after npm ci and playwright install chromium.
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '../frontend')
$previousServer = $env:ECG_COMPONENT_SERVER
$previousUrl = $env:MEDTWIN_WEB_URL
try {
    $env:ECG_COMPONENT_SERVER = '1'
    $env:MEDTWIN_WEB_URL = 'http://127.0.0.1:3378'
    & npx.cmd --no-install tsc --noEmit --incremental false
    if ($LASTEXITCODE) { throw 'Type check failed' }
    & npm.cmd run build
    if ($LASTEXITCODE) { throw 'Build failed' }
    & npx.cmd --no-install playwright test e2e/ecg.spec.ts e2e/medication-screen.spec.ts e2e/twin.spec.ts --workers=1
    if ($LASTEXITCODE) { throw 'Synthetic demonstration failed' }
} finally {
    $env:ECG_COMPONENT_SERVER = $previousServer
    $env:MEDTWIN_WEB_URL = $previousUrl
    Pop-Location
}
