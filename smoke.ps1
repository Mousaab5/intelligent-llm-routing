$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$health=Invoke-RestMethod 'http://127.0.0.1:8765/health'
if ($health.models.Count -ne 5) {throw 'Expected five models'}
$body=@{question='How many rows are in loan?';db_id='financial';tolerance=0.05;floor=0.5} | ConvertTo-Json
$preview=Invoke-RestMethod 'http://127.0.0.1:8765/route' -Method Post -ContentType application/json -Body $body
$draft=Invoke-RestMethod 'http://127.0.0.1:8765/generate' -Method Post -ContentType application/json -Body $body -TimeoutSec 260
if (!$draft.sql -or $draft.model -ne $preview.model) {throw 'Draft and preview inconsistent'}
$dashboard=Invoke-RestMethod 'http://127.0.0.1:8517/_stcore/health'
if ($dashboard -ne 'ok') {throw 'Dashboard health check failed'}
@{services=$health;preview=$preview;draft=$draft;streamlit=$dashboard} | ConvertTo-Json -Depth 8 | Set-Content results/smoke.json
$draft | Select-Object model,sql,seconds | Format-List
Write-Output "Streamlit health $dashboard"
