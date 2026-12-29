#Requires -Version 5.1
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$script = Join-Path $PSScriptRoot "scripts\manage.py"
foreach ($candidate in @("python", "python3", "py")) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        $prefix = @()
        if ($candidate -eq "py") { $prefix = @("-3") }
        & $candidate @prefix -B $script uninstall
        exit $LASTEXITCODE
    }
}
throw "Install Python 3.9 or newer."
