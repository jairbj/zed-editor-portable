@echo off
setlocal
set "ROOT=%~dp0"
if not exist "%ROOT%data\" mkdir "%ROOT%data"
"%ROOT%bin\zed.exe" --user-data-dir "%ROOT%data" %*
