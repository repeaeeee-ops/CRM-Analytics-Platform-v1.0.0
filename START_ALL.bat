@echo off
chcp 65001 >nul
title CRM Analytics Platform - Starting...

echo.
echo ========================================================================
echo   ЗАПУСК CRM ANALYTICS PLATFORM
echo ========================================================================
echo.

cd /d "%~dp0"

echo Запуск бэкенда...
start "CRM Backend" cmd /k "cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo Ожидание запуска бэкенда...
timeout /t 5 /nobreak >nul

echo Запуск фронтенда...
start "CRM Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ========================================================================
echo   ПЛАТФОРМА ЗАПУСКАЕТСЯ...
echo ========================================================================
echo.
echo Подождите 30 секунд, затем откройте в браузере:
echo.
echo   http://localhost:3000/all-events
echo.
echo ========================================================================
echo.

timeout /t 3 /nobreak >nul
exit
