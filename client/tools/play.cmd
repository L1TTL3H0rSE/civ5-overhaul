@echo off
rem C5y: one-command client launch (latest bundle, owner's save, data on E:\civ5-play). Arguments pass through to play.py.
python -B "%~dp0play.py" %*
pause
