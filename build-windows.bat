@echo off
setlocal enabledelayedexpansion

echo ==================================================
echo Plotune Sandbox Extension Builder (Windows)
echo ==================================================

set APP_NAME=plotune_sandbox_ext
set ZIP_NAME=plotune-sandbox-ext-windows-x86_64.zip
set DIST_DIR=dist
set HISTORY_DIR=%DIST_DIR%\history

:: --------------------------------------------------
:: Virtual env
:: --------------------------------------------------
if not exist ".venv\Scripts\activate.bat" (
    python -m venv .venv
)
call .venv\Scripts\activate.bat

pip install --upgrade pip
if exist requirements.txt pip install -r requirements.txt

pip show pyinstaller >nul 2>&1 || pip install pyinstaller

:: --------------------------------------------------
:: History
:: --------------------------------------------------
if not exist "%HISTORY_DIR%" mkdir "%HISTORY_DIR%"

if exist "%DIST_DIR%\%ZIP_NAME%" (
    for /f "tokens=1-6 delims=/:. " %%a in ("%date% %time%") do (
        set TS=%%c%%a%%b_%%d%%e%%f
    )
    move "%DIST_DIR%\%ZIP_NAME%" "%HISTORY_DIR%\%ZIP_NAME%_!TS!"
)

:: --------------------------------------------------
:: Build
:: --------------------------------------------------
pyinstaller ^
  --name %APP_NAME% ^
  --onedir ^
  --noconfirm ^
  src\main.py

:: --------------------------------------------------
:: plugin.json
:: --------------------------------------------------
copy plugin.json %DIST_DIR%\%APP_NAME%\plugin.json /Y

powershell -Command "$p='dist\plotune_sandbox_ext\plugin.json'; $j=Get-Content $p -Raw | ConvertFrom-Json; $j.cmd=@('plotune_sandbox_ext.exe'); $j | ConvertTo-Json -Depth 10 | Set-Content $p -Encoding UTF8"


:: --------------------------------------------------
:: Package
:: --------------------------------------------------
cd %DIST_DIR%
powershell -Command "Compress-Archive -Path %APP_NAME% -DestinationPath %ZIP_NAME% -Force"
certutil -hashfile %ZIP_NAME% SHA256 | findstr /v hash > %ZIP_NAME%.sha256
cd ..

echo ==================================================
echo Windows build completed successfully
echo ==================================================
pause
