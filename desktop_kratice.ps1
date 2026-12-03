# ============================================================
#  desktop_kratice.ps1 - ustvari DESKTOP IKONO za Tekmovanja
#  (FastAPI app, port 8000, poganja zagon.cmd ob tej skripti).
#
#  Uporaba (enkrat, po git clone):
#      powershell -ExecutionPolicy Bypass -File .\desktop_kratice.ps1
#  (ali desni klik na .ps1 -> Run with PowerShell)
#
#  Naredi na namizju:
#    - tekmovanja.lnk  (dvoklik -> zazene app + odpre brskalnik
#                       na http://127.0.0.1:8000)
#    - tekmovanja_run.cmd (pomocni wrapper, ki ga poganja ikona)
#
#  POZOR: datoteka je namenoma ASCII-only (PS 5.1 bere .ps1 brez BOM
#  kot Windows-1252, ne UTF-8 - sumniki bi zlomili stringe).
# ============================================================

$ErrorActionPreference = "Stop"

# Repo je tam, kjer lezi tale skripta.
$Repo = $PSScriptRoot
$CmdFile = Join-Path $Repo "zagon.cmd"
$Url = "http://127.0.0.1:8000"
$Name = "tekmovanja"

if (-not (Test-Path $CmdFile)) {
    Write-Host "OPOZORILO: ni $CmdFile v $Repo - preveri, da si skripto pognal iz repo-ja." -ForegroundColor Red
    exit 1
}

$Desktop = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell

# Pomocni wrapper .cmd na namizju: pocaka, da se app dvigne, nato odpre brskalnik.
$WrapperPath = Join-Path $Desktop "tekmovanja_run.cmd"
$lines = @(
    "@echo off",
    "start `"$($Name) server`" /D `"$Repo`" cmd /k `"$Repo\zagon.cmd`"",
    "ping 127.0.0.1 -n 6 > nul",
    "start `"`" `"$Url`"",
    "exit"
)
Set-Content -Path $WrapperPath -Value $lines -Encoding Ascii

$LnkPath = Join-Path $Desktop "tekmovanja.lnk"
$lnk = $ws.CreateShortcut($LnkPath)
$lnk.TargetPath = $WrapperPath
$lnk.WorkingDirectory = $Repo
$lnk.Description = "Tekmovanja lokalni app"
$lnk.IconLocation = "shell32.dll,13"
$lnk.Save()

Write-Host "Ustvarjena ikona: $LnkPath"
Write-Host ""
Write-Host "KONEC. Na namizju imas ikono 'tekmovanja'. Dvoklik jo zazene"
Write-Host "in odpre brskalnik na http://127.0.0.1:8000"
Write-Host "Ce premaknes repo, izbrisi ikono (in tekmovanja_run.cmd na"
Write-Host "namizju) ter skripto zaeni znova."