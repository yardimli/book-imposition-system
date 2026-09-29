param([string]$DataDirectory)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeFile = Join-Path $projectRoot '.local\runtime.json'
if (!$DataDirectory) {
    if (Test-Path -LiteralPath $runtimeFile) { $DataDirectory = (Get-Content -LiteralPath $runtimeFile -Raw | ConvertFrom-Json).data }
    else { $DataDirectory = "$env:LOCALAPPDATA\FolioImposition" }
}
$resolvedData = [System.IO.Path]::GetFullPath($DataDirectory)
if ($resolvedData.StartsWith($projectRoot + '\', [System.StringComparison]::OrdinalIgnoreCase) -or $resolvedData -eq $projectRoot) { throw 'Choose a private data directory outside the Apache project folder.' }
New-Item -ItemType Directory -Path (Join-Path $projectRoot '.local') -Force | Out-Null
@{data=$resolvedData} | ConvertTo-Json | Set-Content -LiteralPath $runtimeFile
$pythonExe = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pythonExe)) { throw 'Install dependencies in .venv first. See README.md.' }
$env:FOLIO_DATA_DIR = $DataDirectory
New-Item -ItemType Directory -Path $DataDirectory -Force | Out-Null
if (Test-NetConnection -ComputerName 127.0.0.1 -Port 8765 -InformationLevel Quiet -WarningAction SilentlyContinue) {
    Write-Output 'A service is already listening on port 8765. No duplicate processes started.'
    exit
}
$api = Start-Process -FilePath $pythonExe -ArgumentList '-m uvicorn backend.app:app --host 127.0.0.1 --port 8765 --no-proxy-headers' -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $DataDirectory 'api.log') -RedirectStandardError (Join-Path $DataDirectory 'api-error.log')
$worker = Start-Process -FilePath $pythonExe -ArgumentList '-m backend.worker' -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $DataDirectory 'worker.log') -RedirectStandardError (Join-Path $DataDirectory 'worker-error.log')
@{api=$api.Id;worker=$worker.Id;data=$DataDirectory} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $DataDirectory 'processes.json')
Write-Output "BookCoverZone Imposition Service started. Private data: $DataDirectory"
Write-Output 'Open http://localhost/book-imposition-system/'
