@echo off
cd /d "%~dp0"
python fabrica.py auto >> salida\log.txt 2>&1
