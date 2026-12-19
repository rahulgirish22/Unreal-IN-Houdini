@echo off
setlocal
set "HFS=%ProgramFiles%\Side Effects Software\Houdini 22.0.508"
if defined UNREAL_IN_HOUDINI_HFS set "HFS=%UNREAL_IN_HOUDINI_HFS%"
"%HFS%\python313\python.exe" -B "%~dp0install.py" %*
pause
