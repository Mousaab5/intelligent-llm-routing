$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
function Invoke-RoutingCheck([string]$log, [string[]]$paramsList) {
    & $python @paramsList *> "results/$log.log"
    $result = $LASTEXITCODE
    Get-Content "results/$log.log" -Tail 6
    if ($result -ne 0) {throw "Failed $log"}
}
Invoke-RoutingCheck 'specialist_check' @('specialists.py')
Invoke-RoutingCheck 'fit' @('train.py')
Invoke-RoutingCheck 'audit' @('audit.py')
Invoke-RoutingCheck 'tests' @('-m','unittest','-v','test_project')
