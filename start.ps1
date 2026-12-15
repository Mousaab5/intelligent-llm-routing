param([switch]$Open)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path results/router.joblib) -or !(Test-Path results/replay.json)) {throw 'Train the router first.'}
function Test-RoutingService([string]$url) {
    try { return (Invoke-WebRequest $url -TimeoutSec 3).StatusCode -eq 200 }
    catch { return $false }
}
function Start-RoutingService([string]$name,[string]$url,[string[]]$arguments) {
    if (Test-RoutingService $url) {Write-Output "$name already responding at $url";return}
    $proc = Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -WorkingDirectory $PSScriptRoot -PassThru -RedirectStandardOutput "results/$name.out.log" -RedirectStandardError "results/$name.err.log"
    $proc.Id | Set-Content "results/$name.pid"
    for ($i=0;$i -lt 45;$i++) {
        if ($proc.HasExited) {throw "$name exited. See results/$name.err.log"}
        if (Test-RoutingService $url) {Write-Output "$name ready at $url";return}
        Start-Sleep -Seconds 1
    }
    throw "Timed out waiting for $name"
}
Start-RoutingService 'api' 'http://127.0.0.1:8765/health' @('-m','uvicorn','api:app','--host','127.0.0.1','--port','8765')
Start-RoutingService 'dashboard' 'http://127.0.0.1:8517/_stcore/health' @('-m','streamlit','run','app.py','--server.headless','true','--server.address','127.0.0.1','--server.port','8517')
if ($Open) { Start-Process 'http://127.0.0.1:8517' }
