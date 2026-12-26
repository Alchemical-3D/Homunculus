#!/usr/bin/env pwsh
<#
.SYNOPSIS
Homunculus Windows PowerShell Installer Shim (Portable Pure Python 3.10+ Stdlib).
.DESCRIPTION
Resolves a real Python 3.10+ interpreter (skipping Microsoft Store stubs) and delegates to scripts/install.py.
#>
param(
    [ValidateSet("pi", "antigravity", "cursor", "generic")]
    [string]$Client = "pi",
    [string[]]$Packs = @("core"),
    [string]$TargetDir = "",
    [string]$MemoryRoot = "",
    [string]$Workspace = "",
    [string]$PythonBin = "",
    [switch]$Dev,
    [switch]$Upgrade,
    [switch]$Uninstall,
    [switch]$Inspect,
    [switch]$SyncInstalled,
    [switch]$CleanLegacySymlinks,
    [switch]$DryRun,
    [switch]$Check,
    [switch]$Json
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path $PSScriptRoot).Path

function Resolve-RealPython([string]$Requested) {
    $Candidates = @()
    if ($Requested) {
        $Candidates += ,@($Requested, @())
    } elseif ($env:HOMUNCULUS_PYTHON) {
        $Candidates += ,@($env:HOMUNCULUS_PYTHON, @())
    } else {
        $Candidates += ,@("py", @("-3"))
        $Candidates += ,@("python", @())
        $Candidates += ,@("python3", @())
    }

    foreach ($Cand in $Candidates) {
        $Exe = $Cand[0]
        $Prefix = $Cand[1]
        $Cmd = Get-Command $Exe -ErrorAction SilentlyContinue
        if (-not $Cmd) { continue }
        # Skip Microsoft Store alias stubs (%LOCALAPPDATA%\Microsoft\WindowsApps\python*.exe)
        if ($Cmd.Source -match "[/\\]Microsoft[/\\]WindowsApps[/\\]python") { continue }
        try {
            $Resolved = & $Cmd.Source @Prefix -c "import sys; print(sys.executable) if sys.version_info >= (3, 10) else sys.exit(1)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $Resolved) {
                return ($Resolved | Select-Object -First 1).Trim()
            }
        } catch {
            continue
        }
    }
    throw "[ERROR] Python 3.10+ not found (Microsoft Store stubs skipped). Install Python 3.10+ or pass -PythonBin."
}

$PyExe = Resolve-RealPython -Requested $PythonBin
$PacksJoined = (($Packs | Where-Object { $_ -and $_.Trim() }) -join ",")
if (-not $PacksJoined) { $PacksJoined = "core" }
$ArgsList = @("-B", (Join-Path (Join-Path $RepoRoot "scripts") "install.py"))
$PreserveRecorded = ($Inspect -or $SyncInstalled)
if (-not $PreserveRecorded) {
    $ArgsList += @("--client", $Client, "--packs", $PacksJoined, "--python", $PyExe)
} elseif ($PythonBin -or $env:HOMUNCULUS_PYTHON) {
    $ArgsList += @("--python", $PyExe)
}
if ($TargetDir) { $ArgsList += @("--target", $TargetDir) }
if ($MemoryRoot) { $ArgsList += @("--memory-root", $MemoryRoot) }
if ($Workspace) { $ArgsList += @("--workspace", $Workspace) }
if ($Dev) { $ArgsList += "--dev" }
if ($Upgrade) { $ArgsList += "--upgrade" }
if ($Uninstall) { $ArgsList += "--uninstall" }
if ($Inspect) { $ArgsList += "--inspect" }
if ($SyncInstalled) { $ArgsList += "--sync-installed" }
if ($CleanLegacySymlinks) { $ArgsList += "--clean-legacy-symlinks" }
if ($DryRun) { $ArgsList += "--dry-run" }
if ($Check) { $ArgsList += "--check" }
if ($Json) { $ArgsList += "--json" }

& $PyExe @ArgsList
exit $LASTEXITCODE
