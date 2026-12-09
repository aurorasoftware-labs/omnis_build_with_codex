# Administrator-only prerequisite update. No computer restart is requested.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$logPath = Join-Path $projectRoot '.omnis\wsl-install.log'
$statusPath = Join-Path $projectRoot '.omnis\wsl-setup.json'
try {
    & winget install --id Microsoft.WSL --exact --source winget --silent --disable-interactivity --custom '/norestart' *> $logPath
    $installerExit = $LASTEXITCODE
    @{ status = $(if ($installerExit -eq 0 -or $installerExit -eq 3010) { 'installed' } else { 'failed' }); exit_code = $installerExit; restart_required = ($installerExit -eq 3010) } | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding UTF8
} catch {
    @{ status = 'failed'; error = $_.Exception.Message; restart_required = $false } | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding UTF8
}
