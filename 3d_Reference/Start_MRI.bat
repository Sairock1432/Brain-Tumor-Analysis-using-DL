@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto ready
for %%P in (3.12 3.11) do (
 py -%%P -c "import sys" >nul 2>&1
 if not errorlevel 1 (
 py -%%P -m venv .venv
 if exist ".venv\Scripts\python.exe" goto ready
 )
)
for %%P in (312 311) do (
 if exist "%LocalAppData%\Programs\Python\Python%%P\python.exe" (
 "%LocalAppData%\Programs\Python\Python%%P\python.exe" -m venv .venv
 if exist ".venv\Scripts\python.exe" goto ready
 )
)
python -c "import sys; sys.exit(sys.version_info[:2] not in [(3,11),(3,12)])" >nul 2>&1
if errorlevel 1 (
 echo Install 64-bit Python 3.12 with Add to PATH, then reopen this file.
 goto failed
)
python -m venv .venv
if errorlevel 1 goto failed
:ready
set "PYEXE=.venv\Scripts\python.exe"
"%PYEXE%" -c "import SimpleITK,pydicom,fastapi,uvicorn,multipart,sklearn,matplotlib,PIL; assert sklearn.__version__=='1.8.0'" >nul 2>&1
if errorlevel 1 (
 "%PYEXE%" -m pip install -r requirements.txt
 if errorlevel 1 goto failed
)
"%PYEXE%" launch.py
if not errorlevel 1 exit /b 0
:failed
pause
exit /b 1
