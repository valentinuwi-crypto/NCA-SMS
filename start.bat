@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo  NCA-School-Management-System - Django server
echo ============================================
echo.

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Creating virtual environment...
  python -m venv .venv
  if errorlevel 1 goto :error
) else (
  echo [1/4] Virtual environment found.
)

echo [2/4] Installing dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo [3/4] Applying database migrations...
".venv\Scripts\python.exe" manage.py migrate
if errorlevel 1 goto :error

echo [4/4] Ensuring default accounts exist...
".venv\Scripts\python.exe" manage.py seed_roles
if errorlevel 1 goto :error

echo.
echo Starting Django at http://127.0.0.1:8000/
echo Press CTRL+C in this window to stop the server.
echo.
".venv\Scripts\python.exe" manage.py runserver
goto :end

:error
echo.
echo Setup failed. Review the error message above.
pause

:end
pause
