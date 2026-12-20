@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0"
if errorlevel 1 exit /b 1
if not exist compose.yaml (
    echo Missing compose.yaml. Please clone the complete repository.
    goto failed
)
docker compose version >nul 2>&1
if errorlevel 1 (
    echo Please install Docker Desktop with Docker Compose v2.20 or newer.
    goto failed
)
docker info --format "{{.OSType}}" 2>nul | findstr /i /x "linux" >nul
if errorlevel 1 (
    echo Start Docker Desktop, switch to Linux containers, and try again.
    goto failed
)

rem Validate environment values before expanding them in a command.
if not defined SCORES_PORT goto deploy
set SCORES_PORT| findstr /i /r /x "SCORES_PORT=[1-9][0-9]*" >nul
if errorlevel 1 goto badport
if not "%SCORES_PORT:~0,5%"=="%SCORES_PORT%" goto badport
if %SCORES_PORT% GTR 65535 goto badport

:deploy
echo Starting SCORES. The first build may take a while.
docker compose -f compose.yaml up -d --build --wait
if errorlevel 1 (
    echo Check the errors above or run docker compose logs web.
    echo If the port is busy, run set SCORES_PORT=18890 in cmd and try again.
    goto failed
)

rem Read the actual port, including overrides supplied by .env.
set "SCORES_ADDRESS="
for /f "delims=" %%A in ('docker compose -f compose.yaml port web 18889 ^| findstr /r /x "127[.]0[.]0[.]1:[0-9][0-9]*"') do set "SCORES_ADDRESS=%%A"
if not defined SCORES_ADDRESS (
    echo Cannot find a loopback port. Run docker compose ps to inspect the service.
    goto failed
)
echo SCORES is ready at http://%SCORES_ADDRESS%/
if not defined CI start "" "http://%SCORES_ADDRESS%/"
popd
exit /b 0

:badport
echo SCORES_PORT must be a decimal port number from 1 to 65535.
:failed
popd
if not defined CI pause
exit /b 1
