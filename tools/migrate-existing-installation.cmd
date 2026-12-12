@echo off
setlocal

rem Safely copy an existing iDroid/OneDroid system into the OneDroid app.
rem Usage: tools\migrate-existing-installation.cmd [OLD_PACKAGE] [NEW_PACKAGE]

set "OLD_PACKAGE=%~1"
set "NEW_PACKAGE=%~2"
if not defined OLD_PACKAGE set "OLD_PACKAGE=dev.idroid.panel"
if not defined NEW_PACKAGE set "NEW_PACKAGE=dev.onedroid.panel"

if /I "%OLD_PACKAGE%"=="%NEW_PACKAGE%" (
  echo ERROR: source and destination package names must be different.
  exit /b 2
)

where adb >nul 2>&1
if errorlevel 1 (
  echo ERROR: adb was not found. Install Android platform-tools and add adb to PATH.
  exit /b 2
)

adb get-state >nul 2>&1
if errorlevel 1 (
  echo ERROR: no Android device is connected or authorized. Check "adb devices".
  exit /b 2
)

adb shell pm path "%OLD_PACKAGE%" 2>nul | findstr /b /c:"package:" >nul
if errorlevel 1 (
  echo ERROR: source package "%OLD_PACKAGE%" is not installed.
  echo Keep the old app installed until this migration has completed.
  exit /b 3
)

adb shell pm path "%NEW_PACKAGE%" 2>nul | findstr /b /c:"package:" >nul
if errorlevel 1 (
  echo ERROR: destination package "%NEW_PACKAGE%" is not installed.
  exit /b 3
)

rem run-as only works when both APKs are debuggable.
adb shell run-as "%OLD_PACKAGE%" sh -c "test -d files/root -o -d files/firmware -o -d files/watch" >nul 2>&1
if errorlevel 1 (
  echo ERROR: no root/firmware data was found in the source app, or it is not debuggable.
  echo Nothing has been changed in the destination app.
  exit /b 4
)

rem Refuse to merge into an existing installation: that could mix two firmware versions.
adb shell run-as "%NEW_PACKAGE%" sh -c "test ! -e files/root -a ! -e files/firmware -a ! -e files/watch" >nul 2>&1
if errorlevel 1 (
  echo ERROR: destination already contains root, firmware, or watch data.
  echo Nothing was copied. Back up or inspect the destination before retrying.
  exit /b 4
)

echo Stopping the destination app...
adb shell am force-stop "%NEW_PACKAGE%" >nul 2>&1

echo Copying root/firmware data from %OLD_PACKAGE% to %NEW_PACKAGE%...
echo This streams directly through ADB; it does not create a second archive on the phone.
adb exec-out run-as "%OLD_PACKAGE%" sh -c "cd files && tar -cf - root firmware watch device" 2> "%TEMP%\onedroid-migration-source.log" | adb shell -T run-as "%NEW_PACKAGE%" tar -xf - -C files
if errorlevel 1 (
  echo ERROR: the transfer or extraction failed.
  echo Source diagnostics: "%TEMP%\onedroid-migration-source.log"
  echo The source app data was not deleted or modified.
  exit /b 5
)

adb shell run-as "%NEW_PACKAGE%" sh -c "test -f files/root/sbin/launchd -o -f files/watch/root/sbin/launchd" >nul 2>&1
if not errorlevel 1 (
  echo SUCCESS: a prepared system was restored. Reopen OneDroid; the firmware download step should no longer appear.
  exit /b 0
)

adb shell run-as "%NEW_PACKAGE%" sh -c "test -d files/firmware" >nul 2>&1
if not errorlevel 1 (
  echo SUCCESS: firmware download data was restored. Reopen OneDroid; it should offer to resume or install the existing data.
  exit /b 0
)

echo ERROR: transfer finished, but no recognized root or firmware directory was found.
echo Source diagnostics: "%TEMP%\onedroid-migration-source.log"
exit /b 5
