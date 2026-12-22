@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || (echo Cannot open folder. Extract the ZIP first. & pause & exit /b 1)
for %%F in ("runtime\python.exe" "runtime\python312.dll" "runtime\python312.zip" "runtime\python312._pth" "demo_start.py") do if not exist "%%~F" (
  echo Missing %%~F
  echo Please extract the entire ZIP before starting SortingLab.
  pause
  exit /b 1
)
echo SortingLab - Offline demo for Windows x64
echo Keep this window open. If the browser does not open, copy the URL below.
set "mode="
if /I "%~1"=="--check" set "mode=--check"
"runtime\python.exe" -X utf8 -B -u "demo_start.py" %mode%
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" (
  echo Startup failed. Extract the full ZIP to a writable folder on Windows x64.
  echo Close open CSV files in Excel and try again. See the error above.
  pause
)
exit /b %rc%
