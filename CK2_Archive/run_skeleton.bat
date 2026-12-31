@echo off
REM Builds the lightweight modding skeleton into CK2_modding_skeleton next to this .bat
REM Keep this .bat in the SAME folder as make_skeleton.ps1
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File .\make_skeleton.ps1 -Root "C:\Games\Crusader Kings II"
pause
