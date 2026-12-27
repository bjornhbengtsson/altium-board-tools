@echo off
rem Router copilot: the Python side of the Altium HUD. The HUD button "Start copilot" runs the copy of this file
rem that sits next to boardtools.toml in your board repository (the folder the HUD shows as "repo:").
rem Copy it there, then point BOARDTOOLS_HOME at your clone of altium-board-tools: edit the line below, or set a
rem Windows environment variable of that name. Run from inside the clone it needs no edit.
rem Leave this window open while you use the HUD. Close it, or press Ctrl+C, to stop.
title Router copilot (copilot.py --watch)
if exist "%~dp0copilot.py" set "BOARDTOOLS_HOME=%~dp0.."
if not defined BOARDTOOLS_HOME set "BOARDTOOLS_HOME=C:\path\to\altium-board-tools"
cd /d "%~dp0"
python "%BOARDTOOLS_HOME%\router_copilot\copilot.py" --watch
echo.
echo copilot.py has stopped. Press a key to close this window.
pause >nul
