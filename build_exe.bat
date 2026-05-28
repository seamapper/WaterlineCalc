@echo off
setlocal

cd /d "%~dp0"

echo Building MAC Waterline EXE...
python build_exe.py
if errorlevel 1 (
    echo.
    echo Build failed.
    pause
    exit /b 1
)

echo.
echo Build complete. Check the dist folder.
pause
