# Run as administrator. Never restarts Windows automatically.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$statusPath = Join-Path $projectRoot '.omnis\docker-setup.json'
$statusDirectory = Split-Path -Parent $statusPath
New-Item -ItemType Directory -Force -Path $statusDirectory | Out-Null
$result = @{ status = 'running'; restart_required = $false; features = @(); error = $null }
try {
    foreach ($featureName in @('VirtualMachinePlatform', 'Microsoft-Windows-Subsystem-Linux')) {
        $feature = Get-WindowsOptionalFeature -Online -FeatureName $featureName
        if ($feature.State -ne 'Enabled') {
            $enabled = Enable-WindowsOptionalFeature -Online -FeatureName $featureName -All -NoRestart
            if ($enabled.RestartNeeded) { $result.restart_required = $true }
        }
        $result.features += @{ name = $featureName; previous_state = [string]$feature.State }
    }
    $result.status = 'features-ready'
} catch {
    $result.status = 'failed'
    $result.error = $_.Exception.Message
} finally {
    $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $statusPath -Encoding UTF8
}
