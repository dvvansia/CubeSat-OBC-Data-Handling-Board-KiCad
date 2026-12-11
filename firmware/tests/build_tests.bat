@echo off
rem Host build of the driver logic tests with MSVC (Visual Studio 2022 Build Tools).
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d "%~dp0"
if not exist build mkdir build
cl /nologo /W4 /WX /std:c11 /I..\inc /I..\port /Fo:build\ /Fe:build\test_drivers.exe ^
   test_drivers.c mock_port.c ..\src\fram.c ..\src\rtc.c ..\src\sdcard.c ..\src\gpio.c ..\src\spi.c ^
   ..\src\i2c.c ..\src\can.c ..\src\uart.c ..\src\usb.c || exit /b 1
build\test_drivers.exe
