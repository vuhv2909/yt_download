@echo off
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0build_portable.ps1"
pause
