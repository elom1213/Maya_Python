@echo off
rem B00000_License_Checker - standalone launcher (no Maya window needed)
rem Uses mayapy (bundles Python + PySide). Falls back to "python" on PATH.
rem Keep this file ASCII only.
setlocal

set "HERE=%~dp0"
set "PY="

for %%V in (2027 2026 2025 2024 2023 2022) do (
    if not defined PY if exist "%ProgramFiles%\Autodesk\Maya%%V\bin\mayapy.exe" set "PY=%ProgramFiles%\Autodesk\Maya%%V\bin\mayapy.exe"
)

if not defined PY set "PY=python"

"%PY%" "%HERE%launch.py"

if errorlevel 1 (
    echo.
    echo License Checker could not start with: %PY%
    echo Maya 2022 or later, or Python with PySide6, is required.
    pause
)

endlocal
