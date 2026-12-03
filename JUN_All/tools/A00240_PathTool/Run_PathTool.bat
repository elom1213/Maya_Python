@echo off
rem ============================================================================
rem  A00240_PathTool - double-click to open the tool
rem  Python Script by Ji Hun Park / last Update date : 2026-12-03
rem
rem  The tool is a PySide6 app that runs outside Maya (launch.py). It needs a
rem  64-bit Python 3.10+ with PySide6. How a Python is picked, in this order:
rem    py -3.14 .. -3.10, then python on PATH (the Microsoft Store shortcut is
rem    skipped). Each one is RUN and must import PySide6.QtWidgets - "py -3.12"
rem    prints an error but exits 0 when that version is missing.
rem  Then the window opens with pythonw (no console).
rem  Options: --console (run with python.exe so errors stay on screen),
rem           --no-launch (check only, prints READY + the interpreter).
rem ============================================================================
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONSTARTUP="
set "PROBE=%TEMP%\jun_a00240_probe.txt"
set "NO_LAUNCH=0"
set "CONSOLE=0"
for %%A in (%*) do (
    if /i "%%~A"=="--no-launch" set "NO_LAUNCH=1"
    if /i "%%~A"=="--console" set "CONSOLE=1"
)
set "PYEXE="

if not exist "launch.py" (
    echo [ERROR] launch.py not found - run this file from the A00240_PathTool folder.
    pause
    exit /b 1
)

for %%V in (3.14 3.13 3.12 3.11 3.10) do (
    if not defined PYEXE call :probe "py -%%V"
)
if not defined PYEXE (
    for /f "delims=" %%P in ('where python 2^>nul') do (
        if not defined PYEXE call :try_path "%%P"
    )
)
if not defined PYEXE (
    echo [ERROR] No 64-bit Python 3.10+ with PySide6 was found.
    echo         Install Python from https://www.python.org/downloads/windows/
    echo         then run:  py -m pip install PySide6
    if "%NO_LAUNCH%"=="0" pause
    exit /b 1
)

rem pythonw.exe sits next to python.exe. Without it the console flashes but the tool still runs.
set "PYW=%PYEXE:python.exe=pythonw.exe%"
if not exist "%PYW%" set "PYW=%PYEXE%"
if "%NO_LAUNCH%"=="1" (
    echo READY - %PYW%
    exit /b 0
)
if "%CONSOLE%"=="1" (
    "%PYEXE%" "%~dp0launch.py"
    if errorlevel 1 pause
    exit /b 0
)
start "" "%PYW%" "%~dp0launch.py"
exit /b 0

rem ---------------------------------------------------------------------------
:try_path
echo %~1 | find /i "WindowsApps" >nul
if not errorlevel 1 exit /b 0
call :probe "%~1"
exit /b 0

:probe
rem %~1 = "py -3.14" (command) or a full path to python.exe. Sets PYEXE when it is
rem 64-bit 3.10+ and PySide6.QtWidgets really imports.
set "P_LINE="
if exist "%~1" (
    "%~1" -c "import sys; print('JUNPY', *sys.version_info[:2], 64 if sys.maxsize > 2**32 else 32, sys.executable)" > "%PROBE%" 2>nul
) else (
    call %~1 -c "import sys; print('JUNPY', *sys.version_info[:2], 64 if sys.maxsize > 2**32 else 32, sys.executable)" > "%PROBE%" 2>nul
)
if exist "%PROBE%" set /p P_LINE=<"%PROBE%"
del "%PROBE%" >nul 2>&1
if not defined P_LINE exit /b 0
set "P_OK="
set "P_EXE="
for /f "tokens=1-4*" %%a in ("%P_LINE%") do (
    if "%%a"=="JUNPY" (
        set "P_EXE=%%e"
        if "%%b"=="3" if "%%d"=="64" if %%c GEQ 10 set "P_OK=1"
    )
)
if not defined P_OK exit /b 0
"%P_EXE%" -c "import PySide6.QtWidgets" >nul 2>&1
if not errorlevel 1 set "PYEXE=%P_EXE%"
exit /b 0
