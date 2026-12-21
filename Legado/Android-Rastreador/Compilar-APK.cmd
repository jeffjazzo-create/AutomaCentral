@echo off
cd /d "%~dp0"
where gradle >nul 2>&1
if errorlevel 1 (
 echo Abra esta pasta no Android Studio, sincronize o Gradle e use Build ^> Build APK^(s^).
 echo Se usar CLI, instale Gradle 8.9, JDK 17 e Android SDK 35.
 pause
 exit /b 1
)
gradle --no-daemon :app:assembleDebug
if errorlevel 1 exit /b 1
echo APK em app\build\outputs\apk\debug\app-debug.apk
pause
