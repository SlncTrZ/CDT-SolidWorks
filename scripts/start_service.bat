@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   CDT-SolidWorks: On-Demand Service Launcher (PC 171)
echo ============================================================

set "SCRIPT_DIR=%~dp0"
set "REPO_ROOT=%SCRIPT_DIR%.."
cd /d "%REPO_ROOT%"

:: Locate Python
set "PYTHON_EXE="
if exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
    set "PYTHON_EXE=%REPO_ROOT%\.venv\Scripts\python.exe"
) else if exist "%REPO_ROOT%\venv\Scripts\python.exe" (
    set "PYTHON_EXE=%REPO_ROOT%\venv\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if !errorlevel! equ 0 (
        set "PYTHON_EXE=python"
    ) else (
        echo [ERROR] Python not found. Please create a virtualenv in .venv or install Python 3.12+.
        exit /b 1
    )
)

:: Configuration
set "PORT=%~1"
if "%PORT%"=="" set "PORT=8815"

set "CDT_SOLIDWORKS_BIND_HOST=127.0.0.1"
set "CDT_SOLIDWORKS_PORT=%PORT%"
if "%CDT_SOLIDWORKS_ALLOWED_ROOTS%"=="" (
    set "CDT_SOLIDWORKS_ALLOWED_ROOTS=%REPO_ROOT%;%USERPROFILE%\Documents"
)
if "%CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET%"=="" (
    set "CDT_SOLIDWORKS_TOPOLOGY_REFERENCE_SECRET=cdt-sw-session-secret-2026"
)
if "%SOLIDWORKS_MCP_TOKEN%"=="" (
    set "SOLIDWORKS_MCP_TOKEN=cdt-solidworks-session-token"
)

echo [INFO] Python:     %PYTHON_EXE%
echo [INFO] Host:       %CDT_SOLIDWORKS_BIND_HOST%
echo [INFO] Port:       %CDT_SOLIDWORKS_PORT%
echo [INFO] Allowed:    %CDT_SOLIDWORKS_ALLOWED_ROOTS%
echo [INFO] Note:       Requires Windows interactive session with SOLIDWORKS 2024 installed.
echo ------------------------------------------------------------
echo Starting CDT-SolidWorks service...

"%PYTHON_EXE%" -m cdt_solidworks.cli
exit /b %errorlevel%
