<#
.SYNOPSIS
    Homunculus Optional Setup Wrapper for Windows (Tier 3).
.DESCRIPTION
    Optional non-admin workspace initializer for Homunculus on Windows.
    If PowerShell script execution is restricted by corporate IT policy, skip this script
    and point your AI assistant directly to HOMUNCULUS_START_HERE.md (Zero-Install Drop-In Mode).
#>
param(
    [string]$Workspace = (Get-Location).Path,
    [ValidateSet("headless", "obsidian")]
    [string]$MemoryMode = "headless",
    [switch]$DryRun,
    [switch]$Check
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

$PythonCmd = $null
if (Get-Command "python" -ErrorAction SilentlyContinue) {
    $PythonCmd = "python"
} elseif (Get-Command "py" -ErrorAction SilentlyContinue) {
    $PythonCmd = "py"
} else {
    Write-Error "[WARN] Python 3.10+ not found on PATH. Use Zero-Install Drop-In Mode via HOMUNCULUS_START_HERE.md."
    exit 2
}

$AuditScript = Join-Path $ScriptDir "scripts\audit_portability.py"
$PathsScript = Join-Path $ScriptDir "scripts\homunculus_paths.py"

if ($Check) {
    & $PythonCmd $AuditScript --repo $ScriptDir
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $PythonCmd $PathsScript --homunculus-root $ScriptDir --workspace $Workspace --check
    exit $LASTEXITCODE
}

if ($DryRun) {
    Write-Output "[DRY-RUN] Would initialize Homunculus in workspace: $Workspace (memory_mode=$MemoryMode)"
    & $PythonCmd $PathsScript --homunculus-root $ScriptDir --workspace $Workspace --check
    exit $LASTEXITCODE
}

if (-not (Test-Path $Workspace)) {
    New-Item -ItemType Directory -Path $Workspace | Out-Null
}

& $PythonCmd $AuditScript --repo $ScriptDir
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $PythonCmd $PathsScript `
    --homunculus-root $ScriptDir `
    --workspace $Workspace `
    --init-config `
    --memory-mode $MemoryMode `
    --check
exit $LASTEXITCODE
