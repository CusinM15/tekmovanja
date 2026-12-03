@echo off
rem ============================================================
rem  zagon.cmd - enostaven dvoklik za zagon.ps1
rem  (zaobide Execution Policy; skripta samo pozenje: venv+run;
rem  git pull in pip install naredi uporabnik sam na zacetku)
rem ============================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0zagon.ps1"
pause
