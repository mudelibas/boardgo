@echo off
setlocal enabledelayedexpansion

set ROOT_DIR=%~dp0..
cd /d %ROOT_DIR%

python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt

python build\build.py

echo Build complete. See: %ROOT_DIR%\dist\
endlocal

