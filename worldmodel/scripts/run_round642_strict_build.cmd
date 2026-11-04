@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if errorlevel 1 exit /b %errorlevel%
set "CL=%CL% /WX"
cmake -S worldmodel -B worldmodel\build-round642-gate10-ninja -G Ninja -DCMAKE_BUILD_TYPE=Release
if errorlevel 1 exit /b %errorlevel%
cmake --build worldmodel\build-round642-gate10-ninja --parallel 8
