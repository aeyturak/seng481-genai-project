@echo off
setlocal
title PubMedQA Demo - Starter

REM ============================================================
REM  One-click launcher for the PubMedQA demo app.
REM  - starts Streamlit on port 8501
REM  - opens the browser automatically
REM  - keeps this window open as the "server console"
REM    (close this window OR run stop_demo.bat to shut it down)
REM ============================================================

cd /d "%~dp0.."

echo.
echo  ============================================
echo   PubMedQA Demo  -  starting...
echo  ============================================
echo.

REM --- sanity check: python + streamlit ---
python -c "import streamlit" >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Streamlit is not installed for this Python.
    echo          Run:  pip install -r demo\requirements.txt
    echo.
    pause
    exit /b 1
)

REM --- is something already using 8501? ---
set "BUSY="
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:"TCP.*:8501 .*LISTENING"') do (
    if not "%%p"=="0" set "BUSY=1"
)
if defined BUSY goto :busy

echo  Launching on http://localhost:8501
echo  Close this window (or run stop_demo.bat) when you are done.
echo.

REM --- launch streamlit (this blocks until the server stops) ---
python -m streamlit run demo\app.py --server.port 8501 --server.headless true

echo.
echo  Server stopped.
pause
goto :eof

:busy
echo  [WARN] Port 8501 is already in use.
echo         If the app is already running, just open http://localhost:8501
echo         Otherwise run stop_demo.bat first.
echo.
pause
endlocal
exit /b 0
