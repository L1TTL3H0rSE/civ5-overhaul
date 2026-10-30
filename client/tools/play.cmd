@echo off
rem C5y/C5z: play the owner's game with one command (latest bundle, MainMenu, saves in E:\civ5-play\saves). Arguments pass through to play.py.
python -B "%~dp0play.py" %*
pause
