@echo off
setlocal enabledelayedexpansion

echo ==================================================
echo Plotune Sandbox Extension Builder (Windows / onefile)
echo ==================================================

:: --------------------------------------------------
:: Variables
:: --------------------------------------------------
set APP_NAME=plotune_sandbox_ext
set ZIP_NAME=plotune-sandbox-ext-windows-x86_64.zip
set DIST_DIR=dist
set HISTORY_DIR=%DIST_DIR%\history

:: --------------------------------------------------
:: Virtual env
:: --------------------------------------------------
if not exist ".venv\Scripts\activate.bat" (
    echo Creating virtual environment...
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
    echo Archiving old ZIP...
    move "%DIST_DIR%\%ZIP_NAME%" "%HISTORY_DIR%\%ZIP_NAME%_!TS!"
)

:: --------------------------------------------------
:: Build (ONEFILE)
:: --------------------------------------------------
echo Building executable...
pyinstaller ^
  --name %APP_NAME% ^
  --onefile ^
  --noconfirm ^
  src\main.py

:: --------------------------------------------------
:: plugin.json
:: --------------------------------------------------
echo Copying plugin.json...
copy plugin.json "%DIST_DIR%\plugin.json" /Y

echo Patching plugin.json (UTF-8 no BOM)...
python scripts\patch_plugin.py --plugin dist\plugin.json --cmd plotune_sandbox_ext.exe



:: --------------------------------------------------
:: Package (ZIP CONTENT, not folder)
:: --------------------------------------------------
echo Creating ZIP archive...
cd %DIST_DIR%

powershell -NoProfile -Command "Compress-Archive -Path '%APP_NAME%.exe','plugin.json' -DestinationPath '%ZIP_NAME%' -Force"

certutil -hashfile %ZIP_NAME% SHA256 | findstr /v hash > %ZIP_NAME%.sha256

cd ..

echo ==================================================
echo Windows build completed successfully (onefile)
echo ==================================================
pause
