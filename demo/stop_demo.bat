@echo off
setlocal enabledelayedexpansion
title PubMedQA Demo - Stop

REM ============================================================
REM  Stops the PubMedQA demo and frees port 8501.
REM  Kills whatever process is LISTENING on 8501.
REM ============================================================

echo.
echo  ============================================
echo   PubMedQA Demo  -  stopping...
echo  ============================================
echo.

set "PORT=8501"
set "FOUND="
set "KILLED="

for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:"TCP.*:%PORT% .*LISTENING"') do (
    set "PID=%%p"
    if not "!PID!"=="0" if not defined KILLED (
        set "KILLED=!PID!"
        set "FOUND=1"
        echo  Killing PID !PID! on port %PORT% ...
        taskkill /PID !PID! /F >nul 2>&1
    )
)

if not defined FOUND goto :gone
ping -n 2 127.0.0.1 >nul 2>&1
echo.
echo  Port %PORT% is now free.
goto :finish

:gone
echo  Nothing is listening on port %PORT%. The demo may already be closed.

:finish
echo.
echo  Done. You can close this window.
ping -n 4 127.0.0.1 >nul 2>&1
endlocal
