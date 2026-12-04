# ============================================================
#  zagon.ps1 - Tekmovanja (Stankov memorial) na Windows
#  Zazene app: venv (ce ga ni, ga ustvari) -> python run.py
#  POZOR: git pull in pip install naredi uporabnik SAM na zacetku
#  (start.ps1 / rocno v terminalu) - tukaj se vsakic samo pozenemo.
#  Skripto zazeni iz kateregakoli imenika (sama najde repo ob sebi).
#  POZOR: datoteka je namenoma ASCII-only (Windows PowerShell 5.1
#  bere .ps1 brez BOM kot Windows-1252, ne UTF-8 - sumniki bi
#  zlomili stringe). Ne dodajaj sumnikov/specialnih znakov!
# ============================================================

$ErrorActionPreference = "Stop"

# 0) Greva v koren repozitorija (mapa, kjer lezi tale skripta)
Set-Location $PSScriptRoot
Write-Host ""
Write-Host "==============================================" -ForegroundColor DarkGray
Write-Host " Tekmovanja - zagon (repo: $PSScriptRoot)" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor DarkGray

# 1) Najdi Python (Windows: najprej 'py' launcher, potem 'python')
$python = $null
foreach ($cand in @("py", "python")) {
    if (Get-Command $cand -ErrorAction SilentlyContinue) { $python = $cand; break }
}
if (-not $python) {
    Write-Host "Python ni najden. Namesti ga s https://www.python.org/downloads/" -ForegroundColor Red
    Write-Host "in ob namestitvi OBKLJUKAJ 'Add python.exe to PATH'." -ForegroundColor Yellow
    exit 1
}
Write-Host "Python ukaz: $python"

# 2) venv (ustvari samo prvic; pip install opravi uporabnik sam na zacetku)
#    Odporno ustvarjanje: ce venv ze obstaja ampak je nepopoln (npr. po
#    prekinjenem zagonu), ga odstrani in naredi na novo. Poskusa 'py',
#    potem 'python' - ce prvi ne deluje.
$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    if (Test-Path (Join-Path $PSScriptRoot "venv")) {
        Write-Host "Najden nepopoln/poskodovan venv - odstranjujem in ustvarjam na novo." -ForegroundColor Yellow
        Remove-Item -Recurse -Force (Join-Path $PSScriptRoot "venv")
    }
    Write-Host ""
    Write-Host "[1/2] Ustvarjam venv (prvic) ..." -ForegroundColor Cyan
    $venvOk = $false
    foreach ($cand in @("py", "python")) {
        if (-not (Get-Command $cand -ErrorAction SilentlyContinue)) { continue }
        Write-Host "  poskusam: $cand -m venv venv"
        & $cand -m venv venv
        if (($LASTEXITCODE -eq 0) -and (Test-Path $venvPython)) { $venvOk = $true; break }
        # neuspeh: pocisti in poskusi z drugim interpreterjem
        Write-Host "  $cand ni uspel (exit code: $LASTEXITCODE)." -ForegroundColor Yellow
        if (Test-Path (Join-Path $PSScriptRoot "venv")) {
            Remove-Item -Recurse -Force (Join-Path $PSScriptRoot "venv")
        }
    }
    if (-not $venvOk) {
        Write-Host ""
        Write-Host "Napaka pri ustvarjanju venv." -ForegroundColor Red
        Write-Host "Namesti Python s https://www.python.org/downloads/ in OBKLJUKAJ 'Add python.exe to PATH'," -ForegroundColor Yellow
        Write-Host "nato pozeni skripto se enkrat." -ForegroundColor Yellow
        exit 1
    }
}

# 3) zagon
Write-Host ""
Write-Host "[2/2] Aktiviram venv in zaganjam run.py - app na http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "      (ustavi z Ctrl+C)" -ForegroundColor DarkGray
Write-Host ""
& ".\venv\Scripts\Activate.ps1"
python run.py
