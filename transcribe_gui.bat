@echo off
:: Drag-and-drop launcher for Speech to SRT
:: Drop a file on this .bat or double-click for GUI
cd /d "%~dp0"
if "%~1"=="" (
    python "%~dp0transcribe_to_srt.py"
) else (
    python "%~dp0transcribe_to_srt.py" "%~1"
)
if errorlevel 1 pause
