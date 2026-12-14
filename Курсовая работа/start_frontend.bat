@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

echo ======================================================================
echo    VEYRA — Запуск Frontend (React + Vite Dev Server)
echo ======================================================================
echo.

cd /d "%~dp0\frontend"

REM Проверка наличия Node.js и npm
where node > nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js не найден в PATH. Установите Node.js 18+.
    pause
    exit /b 1
)

where npm > nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm не найден в PATH.
    pause
    exit /b 1
)

REM Проверка наличия package.json и node_modules
if not exist "package.json" (
    echo [ERROR] Не найден файл package.json в %CD%.
    pause
    exit /b 1
)

if not exist "node_modules" (
    echo [ERROR] Папка node_modules не найдена!
    echo         Выполните установку зависимостей: npm install
    pause
    exit /b 1
)

REM Проверка занятости порта 5173
netstat -ano | findstr ":5173 " | findstr "LISTENING" > nul 2>&1
if not errorlevel 1 (
    echo [ERROR] Порт 5173 уже занят другим процессом!
    echo         Остановите существующий dev-сервер или освободите порт 5173.
    netstat -ano | findstr ":5173 " | findstr "LISTENING"
    pause
    exit /b 1
)

echo [OK] Зависимости проверены, порт 5173 свободен.
echo [INFO] Локальный адрес приложения: http://localhost:5173
echo [INFO] Примечание: Frontend запускается независимо от Backend.
echo.

call npm run dev
if errorlevel 1 (
    echo.
    echo [ERROR] Frontend завершился с ошибкой (код %errorlevel%).
) else (
    echo.
    echo [INFO] Frontend остановлен.
)

pause
