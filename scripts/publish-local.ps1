$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location $projectRoot
try {
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
    Copy-Item -LiteralPath (Join-Path $projectRoot 'dist\index.html') -Destination (Join-Path $projectRoot 'index.html') -Force
    Copy-Item -LiteralPath (Join-Path $projectRoot 'dist\assets') -Destination $projectRoot -Recurse -Force
} finally { Pop-Location }
