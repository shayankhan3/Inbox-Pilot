$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path .env)) { throw "Missing .env; run setup.ps1 first." }
$secure = Read-Host "Paste Grok xAI API key (hidden)" -AsSecureString
$bstr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try { $grokKey=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
if ([string]::IsNullOrWhiteSpace($grokKey) -or $grokKey -match "[\r\n]") { throw "API key is missing or invalid." }
if ($grokKey -match '^gsk_') { throw "This is a Groq key. Use configure-groq-sheets.ps1 instead. No key was sent." }
Write-Host "Checking available xAI models..."
try {
    $models=Invoke-RestMethod -Uri "https://api.x.ai/v1/models" -Headers @{Authorization="Bearer $grokKey"} -TimeoutSec 20
    $ids=@($models.data | ForEach-Object {$_.id} | Where-Object {$_ -match 'grok' -and $_ -notmatch 'image|video|audio|embedding|vision'} | Sort-Object)
    if ($ids.Count -gt 0) { $ids | ForEach-Object { Write-Host "  $_" } }
} catch { Write-Warning "Model list was unavailable. Enter a text model ID shown in your xAI Console." }
$model=Read-Host "Enter exact Grok text model ID from the list or xAI Console"
if ([string]::IsNullOrWhiteSpace($model) -or $model -notmatch '^[a-zA-Z0-9._:-]+$') { throw "Invalid model ID." }
$sheetUrl=Read-Host "Google Sheet URL (optional, press Enter to skip)"
if ($sheetUrl -and $sheetUrl -notmatch '^https://docs\.google\.com/spreadsheets/d/[A-Za-z0-9_-]+(?:/[^\s]*)?$') { throw "Please enter a valid Google Sheets URL." }
$values=[ordered]@{AI_PROVIDER="grok"; AI_BASE_URL="https://api.x.ai/v1"; AI_MODEL=$model; AI_API_KEY=$grokKey; TASK_DESTINATION="sheets"; GOOGLE_SHEET_URL=$sheetUrl; TRELLO_MODE="mock"; ALLOW_GMAIL_CLOUD_AI="false"}
$lines=@(Get-Content .env)
foreach($pair in $values.GetEnumerator()){
    $pattern="^"+[regex]::Escape($pair.Key)+"="
    $lines=@($lines | Where-Object {$_ -notmatch $pattern})
    $lines += "$($pair.Key)=$($pair.Value)"
}
$lines | Set-Content .env -Encoding utf8
if ($sheetUrl) {
    $sheetId=([regex]::Match($sheetUrl,'/d/([A-Za-z0-9_-]+)')).Groups[1].Value
    $workflow=Get-Content 'n8n/email-triage-grok-sheets.json' -Raw
    $workflow.Replace('YOUR_GOOGLE_SHEET_ID',$sheetId) | Set-Content 'n8n/email-triage-grok-sheets-local.json' -Encoding utf8
    Write-Host "Private configured workflow saved as n8n/email-triage-grok-sheets-local.json."
}
$grokKey=$null
$secure.Dispose()
Write-Host "Private .env updated. Real Gmail cloud processing remains disabled."
docker compose up -d --build
if ($LASTEXITCODE -ne 0){throw "Docker build or restart failed. Your .env is saved; use Docker Desktop terminal to retry."}
Write-Host "Grok + Sheets configured. Wait for backend health, then import n8n/email-triage-grok-sheets.json."

