@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONPATH="
echo This installs Python packages and downloads about 1.35 GB of verified model and runtime files.
echo Phase 2 tools are for development. No paid API is required.
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --only-binary=:all: -r requirements.txt -r requirements-voice.txt
if errorlevel 1 goto failed
"%PY%" scripts\fetch_local.py --server --voice --ffmpeg-win
if errorlevel 1 goto failed
"%PY%" -m backend.local cli doctor
if errorlevel 1 goto failed
echo Setup complete. Read docs\PHASE2.md or open Demo_Phase2.cmd.
popd
pause
exit /b 0
:failed
echo Setup stopped. Check the displayed error, your internet connection, disk space and Python 3.12 x64.
popd
pause
exit /b 1
