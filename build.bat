@echo off
setlocal
cd /d "%~dp0"

echo Upgrading pip/setuptools/wheel for user...
py -3 -m pip install --upgrade pip setuptools wheel --user

echo Installing PyInstaller (user)...
py -3 -m pip install --user pyinstaller

echo Building EXE (onefile)...
py -3 -m PyInstaller --onefile download_qbittorrent_plugins.py
if errorlevel 1 (
  echo Build failed with PyInstaller exit code %ERRORLEVEL%
  exit /b %ERRORLEVEL%
)

echo Build complete. EXE is in dist\download_qbittorrent_plugins.exe
endlocal
pause
