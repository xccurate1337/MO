@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

echo ======================================================================
echo    VEYRA — Запуск Backend (FastAPI + ML + SQLite)
echo ======================================================================
echo.

REM Переход в корневую папку проекта
cd /d "%~dp0"
set "PROJECT_ROOT=%CD%"

REM Активация виртуального окружения, если оно существует
if exist "%PROJECT_ROOT%\.venv\Scripts\activate.bat" (
    echo [INFO] Активация виртуального окружения: %PROJECT_ROOT%\.venv
    call "%PROJECT_ROOT%\.venv\Scripts\activate.bat"
) else if exist "%CD%\.venv\Scripts\activate.bat" (
    echo [INFO] Активация виртуального окружения: %CD%\.venv
    call "%CD%\.venv\Scripts\activate.bat"
) else if exist "%PROJECT_ROOT%\venv\Scripts\activate.bat" (
    echo [INFO] Активация виртуального окружения: %PROJECT_ROOT%\venv
    call "%PROJECT_ROOT%\venv\Scripts\activate.bat"
) else (
    echo [INFO] Виртуальное окружение не найдено, используется системный Python.
)

REM Проверка наличия Python
where python > nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python не найден в PATH. Установите Python 3.10+ или активируйте venv.
    pause
    exit /b 1
)

REM Проверка основных зависимостей
echo [INFO] Проверка зависимостей Python...
python -c "import fastapi, uvicorn, catboost, shap, pandas, httpx, pypdf, docx" 2> nul
if errorlevel 1 (
    echo [ERROR] Не найдены необходимые зависимости Python.
    echo         Выполните: pip install -r "%PROJECT_ROOT%\requirements.txt"
    pause
    exit /b 1
)

REM Проверка занятости порта 8000
netstat -ano | findstr ":8000 " | findstr "LISTENING" > nul 2>&1
if not errorlevel 1 (
    echo [ERROR] Порт 8000 уже занят другим процессом!
    echo         Остановите существующий сервер или освободите порт 8000.
    netstat -ano | findstr ":8000 " | findstr "LISTENING"
    pause
    exit /b 1
)

echo [OK] Зависимости проверены, порт 8000 свободен.
echo [INFO] Запуск FastAPI сервера на http://127.0.0.1:8000 ...
echo        Документация API: http://127.0.0.1:8000/docs
echo.

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
if errorlevel 1 (
    echo.
    echo [ERROR] Backend завершился с ошибкой (код %errorlevel%).
) else (
    echo.
    echo [INFO] Backend остановлен.
)

pause
