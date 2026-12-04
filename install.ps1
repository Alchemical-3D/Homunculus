#!/usr/bin/env pwsh
# Homunculus v2 Cross-Platform PowerShell Installer Shim (Windows / macOS / Linux)
# Pure Python 3.10+ stdlib — 0 pip installs, 0 venvs.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

$PythonBin = $env:HOMUNCULUS_PYTHON
if (-not $PythonBin) {
    foreach ($cand in @("python3", "python", "py")) {
        $found = Get-Command $cand -ErrorAction SilentlyContinue
        if ($found) {
            $PythonBin = $found.Source
            break
        }
    }
}

if (-not $PythonBin) {
    Write-Error "Python 3.10+ not found on PATH. Set HOMUNCULUS_PYTHON or install Python 3.10+."
    exit 1
}

& $PythonBin -B (Join-Path $RepoRoot "scripts/install.py") --python $PythonBin @args
exit $LASTEXITCODE
