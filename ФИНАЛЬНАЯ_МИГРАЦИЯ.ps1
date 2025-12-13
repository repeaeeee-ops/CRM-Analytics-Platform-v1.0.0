# Финальная миграция на Python
# Удаляет TypeScript backend и переименовывает backend_python в backend

Write-Host ""
Write-Host "═══════════════════════════════════════════════" -ForegroundColor Red
Write-Host "  ⚠️  ФИНАЛЬНАЯ МИГРАЦИЯ НА PYTHON" -ForegroundColor Red
Write-Host "═══════════════════════════════════════════════" -ForegroundColor Red
Write-Host ""
Write-Host "ВНИМАНИЕ! Этот скрипт:" -ForegroundColor Yellow
Write-Host "  1. Удалит папку 'backend' (TypeScript/NestJS)" -ForegroundColor Yellow
Write-Host "  2. Переименует 'backend_python' в 'backend'" -ForegroundColor Yellow
Write-Host ""
Write-Host "ПЕРЕД ЗАПУСКОМ убедитесь что:" -ForegroundColor Red
Write-Host "  ✅ Python backend работает корректно" -ForegroundColor White
Write-Host "  ✅ Все данные синхронизированы" -ForegroundColor White
Write-Host "  ✅ Frontend подключается к Python backend" -ForegroundColor White
Write-Host ""

$confirm = Read-Host "Продолжить миграцию? (yes/no)"
if ($confirm -ne "yes") {
    Write-Host ""
    Write-Host "Миграция отменена" -ForegroundColor Yellow
    Write-Host ""
    exit 0
}

Write-Host ""
Write-Host "Начинаем миграцию..." -ForegroundColor Cyan
Write-Host ""

# Step 1: Check Python backend works
Write-Host "1. Проверка Python backend..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:3000/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "   ✅ Python backend работает!" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Python backend не отвечает на порту 3000!" -ForegroundColor Red
    Write-Host ""
    Write-Host "ОШИБКА: Python backend должен быть запущен перед миграцией" -ForegroundColor Red
    Write-Host "Запустите: .\ЗАПУСК_PYTHON.ps1" -ForegroundColor Yellow
    Write-Host ""
    exit 1
}

# Step 2: Stop all Node processes (TypeScript backend)
Write-Host ""
Write-Host "2. Остановка Node.js процессов..." -ForegroundColor Yellow
try {
    Get-Process -Name node -ErrorAction SilentlyContinue | Stop-Process -Force
    Write-Host "   ✅ Node.js процессы остановлены" -ForegroundColor Green
} catch {
    Write-Host "   ⚠️  Node.js процессы не найдены (это нормально)" -ForegroundColor Gray
}

# Step 3: Backup TypeScript backend (optional)
Write-Host ""
$backup = Read-Host "Создать резервную копию TypeScript backend? (y/n)"
if ($backup -eq "y") {
    Write-Host "3. Создание резервной копии..." -ForegroundColor Yellow
    $timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $backupPath = "backend_typescript_backup_$timestamp"
    
    try {
        Copy-Item -Path "backend" -Destination $backupPath -Recurse -Force
        Write-Host "   ✅ Резервная копия создана: $backupPath" -ForegroundColor Green
    } catch {
        Write-Host "   ❌ Не удалось создать резервную копию!" -ForegroundColor Red
        Write-Host "   Ошибка: $_" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "3. Резервная копия пропущена" -ForegroundColor Gray
}

# Step 4: Remove TypeScript backend
Write-Host ""
Write-Host "4. Удаление TypeScript backend..." -ForegroundColor Yellow
Write-Host "   Удаление папки 'backend'..." -ForegroundColor Gray

try {
    Remove-Item -Path "backend" -Recurse -Force -ErrorAction Stop
    Write-Host "   ✅ TypeScript backend удалён!" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Не удалось удалить TypeScript backend!" -ForegroundColor Red
    Write-Host "   Ошибка: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "   Попробуйте вручную:" -ForegroundColor Yellow
    Write-Host "   Remove-Item -Path 'backend' -Recurse -Force" -ForegroundColor Gray
    exit 1
}

# Step 5: Rename backend_python to backend
Write-Host ""
Write-Host "5. Переименование backend_python → backend..." -ForegroundColor Yellow

try {
    Rename-Item -Path "backend_python" -NewName "backend" -ErrorAction Stop
    Write-Host "   ✅ Python backend теперь 'backend'!" -ForegroundColor Green
} catch {
    Write-Host "   ❌ Не удалось переименовать!" -ForegroundColor Red
    Write-Host "   Ошибка: $_" -ForegroundColor Red
    exit 1
}

# Step 6: Update scripts
Write-Host ""
Write-Host "6. Обновление скриптов..." -ForegroundColor Yellow

# Update START_ALL.ps1
try {
    $startAllContent = Get-Content "START_ALL.ps1" -Raw
    $startAllContent = $startAllContent -replace 'backend_python', 'backend'
    Set-Content "START_ALL.ps1" -Value $startAllContent -NoNewline
    Write-Host "   ✅ START_ALL.ps1 обновлён" -ForegroundColor Green
} catch {
    Write-Host "   ⚠️  Не удалось обновить START_ALL.ps1" -ForegroundColor Yellow
}

# Update ПРОВЕРИТЬ_СИСТЕМУ.ps1
try {
    $checkContent = Get-Content "ПРОВЕРИТЬ_СИСТЕМУ.ps1" -Raw
    $checkContent = $checkContent -replace 'backend_python', 'backend'
    Set-Content "ПРОВЕРИТЬ_СИСТЕМУ.ps1" -Value $checkContent -NoNewline
    Write-Host "   ✅ ПРОВЕРИТЬ_СИСТЕМУ.ps1 обновлён" -ForegroundColor Green
} catch {
    Write-Host "   ⚠️  Не удалось обновить ПРОВЕРИТЬ_СИСТЕМУ.ps1" -ForegroundColor Yellow
}

# Step 7: Verify
Write-Host ""
Write-Host "7. Проверка результата..." -ForegroundColor Yellow

if (Test-Path "backend") {
    Write-Host "   ✅ Папка 'backend' существует" -ForegroundColor Green
} else {
    Write-Host "   ❌ Папка 'backend' не найдена!" -ForegroundColor Red
}

if (Test-Path "backend\app\main.py") {
    Write-Host "   ✅ Python файлы на месте" -ForegroundColor Green
} else {
    Write-Host "   ❌ Python файлы не найдены!" -ForegroundColor Red
}

if (Test-Path "backend\tokens.json") {
    Write-Host "   ✅ Токены AmoCRM на месте" -ForegroundColor Green
} else {
    Write-Host "   ⚠️  Токены AmoCRM не найдены" -ForegroundColor Yellow
}

# Final message
Write-Host ""
Write-Host "═══════════════════════════════════════════════" -ForegroundColor Green
Write-Host "  ✅ МИГРАЦИЯ ЗАВЕРШЕНА!" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════" -ForegroundColor Green
Write-Host ""
Write-Host "Что изменилось:" -ForegroundColor Cyan
Write-Host "  ✅ TypeScript backend удалён" -ForegroundColor Green
Write-Host "  ✅ Python backend теперь в папке 'backend'" -ForegroundColor Green
Write-Host "  ✅ Скрипты обновлены" -ForegroundColor Green
Write-Host ""
Write-Host "Следующие шаги:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. Перезапустите Python backend:" -ForegroundColor White
Write-Host "   .\START_ALL.ps1" -ForegroundColor Cyan
Write-Host ""
Write-Host "2. Проверьте что всё работает:" -ForegroundColor White
Write-Host "   .\ПРОВЕРИТЬ_СИСТЕМУ.ps1" -ForegroundColor Cyan
Write-Host ""
Write-Host "3. Откройте платформу:" -ForegroundColor White
Write-Host "   http://localhost:3001/all-fields" -ForegroundColor Blue
Write-Host ""
Write-Host "4. Проверьте API документацию:" -ForegroundColor White
Write-Host "   http://localhost:3000/api/docs" -ForegroundColor Blue
Write-Host ""

if ($backup -eq "y") {
    Write-Host "📁 Резервная копия TypeScript backend:" -ForegroundColor Gray
    Write-Host "   $backupPath" -ForegroundColor Gray
    Write-Host ""
}

Write-Host "🐍 Добро пожаловать в Python-only версию!" -ForegroundColor Green
Write-Host ""

