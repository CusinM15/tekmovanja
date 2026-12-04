# ============================================================
#  zagon.ps1 - Tekmovanja (Stankov memorial) na Windows
#  Zazene app: venv (ce ga ni, ga ustvari) -> run.py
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

# 1) Najdi Python. Ne zanesemo se samo na PATH (uporabnik pogosto
#    pozabi obkljukati 'Add python.exe to PATH'): pogledamo tudi znane
#    mape, kamor Python.org installer in Microsoft Store namestita
#    python.exe. Vsakega kandidata tudi DEJANSKO pozenemo - s tem
#    preskocimo Microsoft Store 'okence' (0-bajtni shim, ki ne tece,
#    ampak samo odpre Store) in pokvarjene namestitve.
function Find-Python {
    $cands = @()

    # a) 'py' launcher, 'python', 'python3' iz PATH
    foreach ($name in @("py", "python", "python3")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source) { $cands += $cmd.Source }
    }

    # b) znane mape: per-user Python.org, C:\Python*, Program Files\Python*
    foreach ($base in @((Join-Path $env:LOCALAPPDATA "Programs\Python"), "C:\Python", $env:ProgramFiles)) {
        if (Test-Path $base) {
            $dirs = Get-ChildItem -Path $base -Directory -Filter "Python*" -ErrorAction SilentlyContinue
            foreach ($d in $dirs) {
                $p = Join-Path $d.FullName "python.exe"
                if (Test-Path $p) { $cands += $p }
            }
        }
    }

    # c) py launcher brez PATH (per-user ali System32)
    foreach ($p in @((Join-Path $env:LOCALAPPDATA "Programs\Python\Launcher\py.exe"), (Join-Path $env:WINDIR "py.exe"))) {
        if (Test-Path $p) { $cands += $p }
    }

    # d) Microsoft Store python (realna namestitev je velika datoteka;
    #    0-bajtni shim = samo okence -> preskoci ga)
    $store = Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps\python.exe"
    if ((Test-Path $store) -and ((Get-Item $store).Length -gt 1MB)) { $cands += $store }

    # Preizkusi vsakega kandidata, prvi delujoc zmaga
    foreach ($c in $cands) {
        if (-not (Test-Path $c)) { continue }
        if ((Get-Item $c).Length -eq 0) { continue }   # Store shim / prazna datoteka
        $oldEAP = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try {
            if ($c -like "*py.exe") {
                & $c -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" 2>$null | Out-Null
            } else {
                & $c -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" 2>$null | Out-Null
            }
            $rc = $LASTEXITCODE
        } catch {
            $rc = 1
        }
        $ErrorActionPreference = $oldEAP
        if ($rc -eq 0) { return $c }
    }
    return $null
}

$python = Find-Python
if (-not $python) {
    Write-Host ""
    Write-Host "Python ni bil najden (niti na PATH niti v znanih mapah)." -ForegroundColor Red
    Write-Host "Namesti ga s https://www.python.org/downloads/ in OBKLJUKAJ" -ForegroundColor Yellow
    Write-Host "'Add python.exe to PATH'. Nato zapri in odpri PowerShell" -ForegroundColor Yellow
    Write-Host "in pozeni skripto se enkrat." -ForegroundColor Yellow
    exit 1
}
Write-Host "Python: $python"

# 2) venv (ustvari samo prvic; pip install opravi uporabnik sam na zacetku)
#    Odporno ustvarjanje: ce venv ze obstaja ampak je nepopoln (npr. po
#    prekinjenem zagonu), ga odstrani in naredi na novo.
$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    if (Test-Path (Join-Path $PSScriptRoot "venv")) {
        Write-Host "Najden nepopoln/poskodovan venv - odstranjujem in ustvarjam na novo." -ForegroundColor Yellow
        Remove-Item -Recurse -Force (Join-Path $PSScriptRoot "venv")
    }
    Write-Host ""
    Write-Host "[1/2] Ustvarjam venv (prvic) ..." -ForegroundColor Cyan
    $oldEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $python -m venv venv
        $rc = $LASTEXITCODE
    } catch {
        $rc = 1
    }
    $ErrorActionPreference = $oldEAP
    if (($rc -ne 0) -or (-not (Test-Path $venvPython))) {
        Write-Host ""
        Write-Host "Napaka pri ustvarjanju venv (exit code: $rc)." -ForegroundColor Red
        Write-Host "Python je bil najden, ampak 'python -m venv' ni deloval." -ForegroundColor Yellow
        Write-Host "Preveri namesceno verzijo (potrebna 3.8+): $python" -ForegroundColor Yellow
        exit 1
    }
}

# 3) zagon (direktno venv python - brez zanasnja na PATH)
Write-Host ""
Write-Host "[2/2] Zaganjam run.py - app na http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "      (ustavi z Ctrl+C)" -ForegroundColor DarkGray
Write-Host ""
& $venvPython run.py
