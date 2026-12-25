@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONPATH="
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m backend.demo --render
) else (
    echo Run Setup_Phase2.cmd first.
)
popd
pause
