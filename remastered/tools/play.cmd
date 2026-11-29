@echo off
rem Boot Hitman C47 straight into a level (windowed, top-left), skipping intro/menus/laptop.
rem Usage: play C1_3     (or: play C1_HongKong\C1_1_Laptop.zip  for the shop)
python "%~dp0c47test.py" %1 --wait 0 --keep
