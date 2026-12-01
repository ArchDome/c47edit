@echo off
rem Laptop test status window for the C47 project: shows the PC's tests running here and when it's safe to close
rem the lid. Double-click it. Closing the window changes nothing; the tests don't need it.
rem (-ExecutionPolicy Bypass applies to this one window only; no setting is changed.)
start "" powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0laptop_viewer.ps1"
