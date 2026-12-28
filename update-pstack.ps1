#Requires -Version 5.1
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$UserHome = if ($env:USERPROFILE) { $env:USERPROFILE } elseif ($env:HOME) { $env:HOME } else { $HOME }
$StackDir = if ($env:AGENT_STACK_DIR) { $env:AGENT_STACK_DIR } else { Join-Path $UserHome ".agent-stack" }
$UpstreamDir = Join-Path $StackDir "upstream-pstack"
$PstackRepo = "https://github.com/backnotprop/pstack.git"

if (Test-Path (Join-Path $UpstreamDir ".git")) {
    Write-Host "Pulling latest upstream pstack ($PstackRepo)..."
    git -C $UpstreamDir pull --ff-only
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "Cloning upstream pstack ($PstackRepo) into $UpstreamDir..."
    git clone --depth 1 $PstackRepo $UpstreamDir
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "Wiring stack and linking skills..."
& (Join-Path $StackDir "install.ps1")
exit $LASTEXITCODE
