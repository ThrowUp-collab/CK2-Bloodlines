@echo off
REM Dry run: shows the plan and sizes only, writes nothing.
REM Keep this .bat in the SAME folder as make_skeleton.ps1
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File .\make_skeleton.ps1 -Root "C:\Games\Crusader Kings II" -DryRun
pause
