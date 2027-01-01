$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path .env)) { throw "Missing project .env." }
$secure = Read-Host "Paste NEW Groq API key (hidden, starts with gsk_)" -AsSecureString
$bstr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try { $groqKey=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
if ($groqKey -notmatch '^gsk_[A-Za-z0-9_-]+$') { throw "Expected a Groq API key starting with gsk_." }
Write-Host "Checking models at the official Groq API..."
try {
    $models=Invoke-RestMethod -Uri "https://api.groq.com/openai/v1/models" -Headers @{Authorization="Bearer $groqKey"} -TimeoutSec 20
} catch { throw "Groq model list request failed. Check key validity, connectivity, and account access at console.groq.com. No configuration was changed." }
$ids=@($models.data | ForEach-Object {$_.id} | Sort-Object)
if (-not $ids.Count){throw "No models returned by Groq."}
Write-Host "Groq key accepted. Available models:"
$ids | ForEach-Object { Write-Host "  $_" }
$recommended=@('llama-3.3-70b-versatile','llama-3.1-8b-instant','openai/gpt-oss-20b') | Where-Object {$ids -contains $_} | Select-Object -First 1
if ($recommended) {
    $model=Read-Host "Text model ID (press Enter for $recommended)"
    if (-not $model) { $model=$recommended }
} else { $model=Read-Host "Enter exact text model ID (must support JSON output)" }
if ($ids -notcontains $model) { throw "Model ID is not in the available model list." }
$sheetUrl=Read-Host "Google Sheet URL (optional, press Enter to skip)"
if ($sheetUrl -and $sheetUrl -notmatch '^https://docs\.google\.com/spreadsheets/d/[A-Za-z0-9_-]+(?:/[^\s]*)?$') { throw "Please enter a valid Google Sheets URL." }
$values=[ordered]@{AI_PROVIDER="groq"; AI_BASE_URL="https://api.groq.com/openai/v1"; AI_MODEL=$model; AI_API_KEY=$groqKey; TASK_DESTINATION="sheets"; GOOGLE_SHEET_URL=$sheetUrl; TRELLO_MODE="mock"; ALLOW_GMAIL_CLOUD_AI="false"}
$lines=@(Get-Content .env)
foreach($pair in $values.GetEnumerator()){
    $pattern="^"+[regex]::Escape($pair.Key)+"="
    $lines=@($lines | Where-Object {$_ -notmatch $pattern})
    $lines += "$($pair.Key)=$($pair.Value)"
}
$lines | Set-Content .env -Encoding utf8
if ($sheetUrl) {
    $sheetId=([regex]::Match($sheetUrl,'/d/([A-Za-z0-9_-]+)')).Groups[1].Value
    (Get-Content 'n8n/email-triage-groq-sheets.json' -Raw).Replace('YOUR_GOOGLE_SHEET_ID',$sheetId) | Set-Content 'n8n/email-triage-groq-sheets-local.json' -Encoding utf8
    Write-Host "Private configured workflow saved as n8n/email-triage-groq-sheets-local.json."
}
$groqKey=$null
$secure.Dispose()
Write-Host "Private configuration saved. Gmail cloud processing remains disabled."
docker compose up -d --build
if ($LASTEXITCODE -ne 0){throw "Docker build failed; retry docker compose up -d --build in Docker Desktop terminal."}
Write-Host "Groq + Sheets configured. Import n8n/email-triage-groq-sheets.json (or the -local version)."
