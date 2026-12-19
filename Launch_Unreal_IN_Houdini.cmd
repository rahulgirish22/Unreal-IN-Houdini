@echo off
setlocal
set "HFS=%ProgramFiles%\Side Effects Software\Houdini 22.0.508"
if defined UNREAL_IN_HOUDINI_HFS set "HFS=%UNREAL_IN_HOUDINI_HFS%"
set "HDUE=%~dp0."
if not exist "%HFS%\bin\hindie.exe" goto fail
if not exist "%HDUE%\runtime.json" goto fail
if not exist "%HDUE%\runtime\Windows\HdUEBackend\HdUEBackend.uproject" goto fail
set "HDUE_HOUDINI_ENABLE=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "HDUE_ENGINE_ROOT="
set "HDUE_EDITOR_ROOT="
set "HDUE_RUNTIME_CONFIG=%HDUE%\runtime.json"
set "HDUE_VERSION=v0.7.1"
set "HDUE_BACKEND_DLL="
set "HDUE_GPU_FRAMES="
set "UIH_FUSED_OCIO=1"
set "UIH_SHARED_TRANSFER=1"
set "UIH_FAST_TRANSFER=1"
set "UIH_HOLD_FRAME=1"
set "HDUE_TRACE_TIMING="
set "HDUE_TRACE_FILE="
set "HOUDINI_PACKAGE_SKIPLIST=hdUE,RAhdUE,Unreal_IN_Houdini"
set "PLUGIN=%HDUE%\plugin"
set "INTEGRATION=%HDUE%\houdini"
if not exist "%PLUGIN%\Release\hdUE_Houdini22.dll" goto fail
if not exist "%INTEGRATION%\UsdRenderers.json" goto fail
set "HOUDINI_PATH=%INTEGRATION%;&"
set "PXR_PLUGINPATH_NAME=%HFS%\bin\usd_plugins;%HFS%\houdini\dso\usd_plugins;%PLUGIN%\resources"
set "PYTHONPATH="
set "PATH=%HFS%\bin;%HFS%\python313;%PATH%"
if /I "%~1"=="check" (
 set HDUE_RUNTIME_CONFIG
 set PXR_PLUGINPATH_NAME
 set UIH_FUSED_OCIO
 set UIH_SHARED_TRANSFER
 exit /b 0
)
if exist "%INTEGRATION%\otls\hdue_rendersettings.hda" goto ready
echo Preparing Unreal IN Houdini Render Settings for Auto 4K...
"%HFS%\bin\hython.exe" "%HDUE%\make_settings.py" >"%HDUE%\settings.log" 2>&1
if errorlevel 1 goto failedsettings
move /y "%HDUE%\Generated\hdue_rendersettings.hda" "%INTEGRATION%\otls\hdue_rendersettings.hda" >nul
if errorlevel 1 goto failedsettings
:ready
if exist "%HDUE%\Generated\labels-v1.ok" goto launch
"%HFS%\bin\hython.exe" "%HDUE%\brand_assets.py" >>"%HDUE%\settings.log" 2>&1
if errorlevel 1 goto failedsettings
:launch
start "" "%HFS%\bin\hindie.exe"
exit /b 0
:fail
echo Cannot locate Houdini Indie 22.0.508 or the complete runtime. Check the Unreal IN Houdini folder.
pause
exit /b 1

:failedsettings
echo Settings generation failed. See "%HDUE%\settings.log".
pause
exit /b 1
