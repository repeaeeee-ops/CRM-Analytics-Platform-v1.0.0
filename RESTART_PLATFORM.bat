@echo off
chcp 65001 >nul
title CRM Analytics Platform - Restarting...
color 0A

echo.
echo ========================================================================
echo   ПЕРЕЗАПУСК CRM ANALYTICS PLATFORM
echo ========================================================================
echo.

cd /d "%~dp0"

echo [1/4] Остановка старых процессов...
taskkill /F /IM python.exe /T 2>nul
taskkill /F /IM node.exe /T 2>nul
timeout /t 2 /nobreak >nul

echo [2/4] Запуск бэкенда на порту 8000...
start "CRM Backend" cmd /k "cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo [3/4] Ожидание запуска бэкенда...
timeout /t 8 /nobreak >nul

echo [4/4] Запуск фронтенда...
start "CRM Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ========================================================================
echo   ✅ ПЛАТФОРМА ЗАПУЩЕНА!
echo ========================================================================
echo.
echo Подождите 15-20 секунд, затем откройте в браузере:
echo.
echo   📊 Полная таблица (92 поля):
echo      http://localhost:3000/all-data
echo      http://localhost:3001/all-data
echo.
echo   📈 События:
echo      http://localhost:3000/all-events
echo.
echo ========================================================================
echo.
echo Нажмите любую клавишу для выхода...
pause >nul
