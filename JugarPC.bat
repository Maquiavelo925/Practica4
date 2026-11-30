@echo off
setlocal
rem Version de escritorio (sin gafas) de la Canasta del Tiempo: misma sala, WASD + raton.
rem Abre el mapa L_Practica4_PC directamente en modo juego, en ventana. Esc o Alt+F4 para salir.
rem Si UE 5.8 no esta en la ruta por defecto: set UE_ROOT=D:\Ruta\UE_5.8

set "PROJECT=%~dp0Practica4.uproject"
if not defined UE_ROOT set "UE_ROOT=C:\Program Files\Epic Games\UE_5.8"
set "UE_EDITOR=%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"

if not exist "%UE_EDITOR%" (
    echo [ERROR] No se encuentra Unreal Engine 5.8 en "%UE_ROOT%"
    pause
    exit /b 1
)

start "" "%UE_EDITOR%" "%PROJECT%" /Game/Practica4/L_Practica4_PC -game -nohmd -windowed -ResX=1600 -ResY=900
