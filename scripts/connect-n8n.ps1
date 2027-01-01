$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$network = "internship-email-triage_default"
$running = @(docker ps --format '{{.Names}}|{{.Image}}')
if ($LASTEXITCODE -ne 0) { throw "Docker engine is inaccessible. Run this script in your normal Docker-enabled PowerShell." }
$candidates = @($running | Where-Object { ($_ -split '\|',2)[1] -match '(^|/)n8n(?=[:@]|$)' })
if ($candidates.Count -ne 1) {
    Write-Host "Expected exactly one running n8n container; found $($candidates.Count)."
    $running | ForEach-Object { Write-Host $_ }
    throw "Start the intended n8n container, or identify it before changing network settings."
}
$name = ($candidates[0] -split '\|',2)[0]
docker network inspect $network --format '{{.Name}}' | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Start Inbox Pilot with docker compose up -d first." }
$networks = docker inspect $name --format '{{json .NetworkSettings.Networks}}' | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw "Cannot inspect the selected n8n container." }
if ($networks.PSObject.Properties.Name -notcontains $network) {
    docker network connect $network $name
    if ($LASTEXITCODE -ne 0) { throw "Docker network connection failed." }
}
Write-Host "Connected $name to $network (existing networks and volumes preserved)."
docker exec $name node -e "fetch('http://triage:8000/api/health').then(async r=>{console.log('Backend HTTP '+r.status+' '+await r.text());if(!r.ok)process.exitCode=1}).catch(e=>{console.error(e.message);process.exitCode=1})"
if ($LASTEXITCODE -ne 0) { throw "Network attached, but backend health check from n8n failed." }
Write-Host "SUCCESS: n8n can reach Inbox Pilot. Import the workflow and configure Header Auth next."
