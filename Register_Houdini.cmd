@echo off
setlocal
set "HFS=%ProgramFiles%\Side Effects Software\Houdini 22.0.508"
if defined UNREAL_IN_HOUDINI_HFS set "HFS=%UNREAL_IN_HOUDINI_HFS%"
echo Registering Unreal IN Houdini 1.0.0 for Houdini 22.0...
echo This prepares Render Settings and verifies the package in a new Houdini process.
"%HFS%\python313\python.exe" -B "%~dp0register_package.py"
if errorlevel 1 (
 echo Registration failed. See registration.log in this folder.
 pause
 exit /b 1
)
echo Registered. Start Houdini normally.
timeout /t 5 >nul
