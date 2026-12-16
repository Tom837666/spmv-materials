@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist "%~dp0..\..\work\toolcheck\ucrt64\bin\g++.exe" set "PATH=%~dp0..\..\work\toolcheck\ucrt64\bin;%PATH%"
python -B -u tools\demo.py
set "result=%ERRORLEVEL%"
if not "%result%"=="0" echo Please check the error above. The original measurements are unchanged.
if not defined SPMV_NO_PAUSE pause
exit /b %result%
