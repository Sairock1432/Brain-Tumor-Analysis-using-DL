@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 (
    echo ERROR: Could not open the project directory.
    pause
    exit /b 1
)

set "VENV_PY=%~dp0venv\Scripts\python.exe"
if not exist "%VENV_PY%" goto :create_venv
goto :check_dependencies

:create_venv
echo No project virtual environment found. Looking for Python 3.11 or 3.12...
set "BOOTSTRAP="
for %%P in (python python3) do (
    where %%P >nul 2>nul
    if not errorlevel 1 (
        set "PY_VER="
        for /f "delims=" %%V in ('%%P -c "import sys; print(str(sys.version_info.major)+'_'+str(sys.version_info.minor))" 2^>nul') do set "PY_VER=%%V"
        if "!PY_VER!"=="3_11" set "BOOTSTRAP=%%P"
        if "!PY_VER!"=="3_12" set "BOOTSTRAP=%%P"
    )
)
if defined BOOTSTRAP (
    call !BOOTSTRAP! -m venv "%~dp0venv"
    if errorlevel 1 goto :venv_error
) else (
    where py >nul 2>nul
    if errorlevel 1 (
        echo ERROR: Python 3.11 or 3.12 was not found on PATH.
        echo Install Python and ensure the python command is available, then retry.
        pause
        exit /b 1
    )
    py -3.12 -m venv "%~dp0venv" >nul 2>nul
    if errorlevel 1 py -3.11 -m venv "%~dp0venv"
    if errorlevel 1 goto :venv_error
)
if not exist "%VENV_PY%" goto :venv_error

:check_dependencies
"%VENV_PY%" -c "import fastapi,joblib,numpy,PIL,scipy,matplotlib,sklearn,threadpoolctl,uvicorn,SimpleITK,pydicom,httpx; assert sklearn.__version__ == '1.8.0'" >nul 2>nul
if errorlevel 1 (
    echo Installing or repairing project dependencies...
    "%VENV_PY%" -m pip install --upgrade pip
    if errorlevel 1 goto :dependency_error
    "%VENV_PY%" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 goto :dependency_error
)
"%VENV_PY%" -m pip check
if errorlevel 1 goto :dependency_error

set "PORT="
for /f %%P in ('powershell -NoProfile -Command "$used=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty LocalPort); 8000..8010 | Where-Object { $_ -notin $used } | Select-Object -First 1"') do set "PORT=%%P"
if not defined PORT (
    echo ERROR: Could not find an available port between 8000 and 8010.
    pause
    exit /b 1
)

echo Starting MRI Studio on http://127.0.0.1:%PORT%/
start "MRI Studio API" /min "%VENV_PY%" -m uvicorn app:app --host 127.0.0.1 --port %PORT% --reload
for /L %%I in (1,1,30) do (
    powershell -NoProfile -Command "try { if ((Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:%PORT%/' -TimeoutSec 2).StatusCode -eq 200) { exit 0 } } catch { }; exit 1" >nul 2>nul
    if not errorlevel 1 goto :server_ready
    timeout /t 1 /nobreak >nul
)
echo ERROR: The API did not become ready. Check the minimized MRI Studio API window.
pause
exit /b 1

:server_ready
start "" "http://127.0.0.1:%PORT%/"
echo MRI Studio is running at http://127.0.0.1:%PORT%/
echo Close the MRI Studio API window to stop the server.
exit /b 0

:venv_error
echo ERROR: Could not create the virtual environment.
pause
exit /b 1

:dependency_error
echo ERROR: Dependency installation or validation failed.
pause
exit /b 1
