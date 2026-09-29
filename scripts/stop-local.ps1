$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeFile = Join-Path $projectRoot '.local\runtime.json'
if (!(Test-Path -LiteralPath $runtimeFile)) { Write-Output 'No saved local service configuration.'; exit }
$runtime = Get-Content -LiteralPath $runtimeFile -Raw | ConvertFrom-Json
$processFile = Join-Path $runtime.data 'processes.json'
if (!(Test-Path -LiteralPath $processFile)) { Write-Output 'No saved service process IDs.'; exit }
$ids = Get-Content -LiteralPath $processFile -Raw | ConvertFrom-Json
foreach ($serviceId in @($ids.api, $ids.worker)) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$serviceId" -ErrorAction SilentlyContinue
    if ($process -and $process.CommandLine -like "*$projectRoot*" -and ($process.CommandLine -like '*backend.app:app*' -or $process.CommandLine -like '*backend.worker*')) {
        Stop-Process -Id $serviceId
    }
}
Write-Output 'Stopped the recorded BookCoverZone services. Projects remain saved.'
