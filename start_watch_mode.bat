@echo off
title Watch Mode - Speech to SRT
cd /d "%~dp0"

echo.
echo  =============================================
echo   Speech to SRT - WATCH MODE
echo  =============================================
echo.
echo  Input folder:  %~dp0input
echo  Output folder: %~dp0output
echo.
echo  Drop audio/video files into the "input" folder
echo  and SRT files will appear in the "output" folder.
echo.
echo  Press Ctrl+C to stop watching.
echo.
echo  =============================================
echo.

:: Use tiny model for fast testing. Change to auto/medium/large for production.
python "%~dp0transcribe_to_srt.py" --cli --watch -i "%~dp0input" -o "%~dp0output" -m tiny

pause
