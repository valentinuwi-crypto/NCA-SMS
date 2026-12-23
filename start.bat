@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo  NCA School Management - Node.js + Express
echo ============================================

where npm.cmd >nul 2>nul
if errorlevel 1 (
  echo Node.js npm.cmd was not found. Install Node.js 20 or newer.
  pause
  exit /b 1
)

if not exist "node_modules\" (
  echo Installing dependencies...
  call npm.cmd install
  if errorlevel 1 goto :error
)

echo Generating Prisma Client...
call npm.cmd run db:generate
if errorlevel 1 goto :error

echo Seeding Neon accounts...
call npm.cmd run db:seed
if errorlevel 1 goto :error

echo Starting NCA School Management...
call npm.cmd start
goto :end

:error
echo.
echo Setup failed. Review the error message above.
pause

:end
pause
