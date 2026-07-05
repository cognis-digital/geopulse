<#
  geopulse installer for Windows (PowerShell). Idempotent.
  Creates a project virtualenv at .\.venv, installs geopulse editable
  (with dev extras), verifies the CLI, and prints next steps.

  Usage:  powershell -ExecutionPolicy Bypass -File .\install.ps1
#>
$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Here

$Venv   = Join-Path $Here ".venv"
$Extras = if ($env:GEOPULSE_EXTRAS) { $env:GEOPULSE_EXTRAS } else { ".[dev]" }

# --- locate a suitable Python (3.10+) --------------------------------------
$Py = $null
foreach ($cand in @("python", "py")) {
    $cmd = Get-Command $cand -ErrorAction SilentlyContinue
    if ($cmd) {
        & $cmd.Source -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) { $Py = $cmd.Source; break }
    }
}
if (-not $Py) { Write-Error "Python 3.10+ is required but was not found on PATH."; exit 1 }
Write-Host "==> Using $(& $Py --version) ($Py)"

# --- create venv (idempotent) ----------------------------------------------
$VenvPy = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $VenvPy)) {
    Write-Host "==> Creating virtualenv at $Venv"
    & $Py -m venv $Venv
} else {
    Write-Host "==> Reusing existing virtualenv at $Venv"
}

# --- install ----------------------------------------------------------------
Write-Host "==> Upgrading pip"
& $VenvPy -m pip install --upgrade pip | Out-Null
Write-Host "==> Installing geopulse (editable) with extras: $Extras"
& $VenvPy -m pip install -e $Extras

# --- verify -----------------------------------------------------------------
Write-Host "==> Verifying the geopulse CLI"
& $VenvPy -m geopulse list-sources | Out-Null
if ($LASTEXITCODE -eq 0) { Write-Host "    list-sources OK" }

Write-Host ""
Write-Host "geopulse installed successfully."
Write-Host ""
Write-Host "Next steps:"
Write-Host "  .\.venv\Scripts\Activate.ps1                          # activate the venv"
Write-Host "  geopulse list-sources                                # show wired public feeds"
Write-Host "  geopulse --offline export -c all -f kmz -o sa.kmz     # Google Earth package"
Write-Host "  geopulse --offline export -c all -f datapackage -o sa.zip  # ATAK data package"
Write-Host ""
Write-Host "Or run without activating:"
Write-Host "  & `"$VenvPy`" -m geopulse list-sources"
