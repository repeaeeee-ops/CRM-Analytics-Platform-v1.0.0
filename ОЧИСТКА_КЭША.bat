@echo off
chcp 65001 >nul
cls

echo.
echo ==================================================================
echo   ПОЛНАЯ ОЧИСТКА И ПЕРЕЗАПУСК
echo ==================================================================
echo.

echo Останавливаем все процессы...
taskkill /F /IM node.exe >nul 2>&1
taskkill /F /IM python.exe >nul 2>&1
timeout /t 2 /nobreak >nul

echo Удаляем .next кэш...
if exist "frontend\.next" rmdir /s /q "frontend\.next"

echo Запускаем Backend...
start "Backend" cmd /k "cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 8 /nobreak >nul

echo Запускаем Frontend...
start "Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ==================================================================
echo   ОЖИДАНИЕ ЗАПУСКА (30 секунд)...
echo ==================================================================
echo.
timeout /t 30 /nobreak >nul

echo.
echo ==================================================================
echo   ПЛАТФОРМА ЗАПУЩЕНА!
echo ==================================================================
echo.
echo Откройте: http://localhost:3001/all-data
echo.
echo ВАЖНО:
echo 1. Нажмите Ctrl+Shift+Delete
echo 2. Очистите кэш и cookies
echo 3. Закройте все вкладки
echo 4. Откройте новую вкладку
echo 5. Введите: http://localhost:3001/all-data
echo.
pause

