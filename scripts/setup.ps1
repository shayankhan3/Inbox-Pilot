param([switch]$Start)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path .env)) {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    $key = [Convert]::ToBase64String($bytes).Replace('+','-').Replace('/','_').TrimEnd('=')
    $example = Get-Content .env.example -Raw
    $example.Replace("APP_API_KEY=", "APP_API_KEY=$key") | Set-Content .env -Encoding utf8
    Write-Host "Created private .env with a random API key. Open it locally to retrieve the key."
} else {
    Write-Host "Existing .env preserved."
}
if ($Start) {
    docker compose up -d --build
    if ($LASTEXITCODE -ne 0) { throw "Docker startup failed; ensure Docker Desktop is running." }
    Write-Host "Dashboard: http://localhost:8010"
}
