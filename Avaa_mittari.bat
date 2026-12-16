@echo off
rem Avaa sahkomittarin selaimeen ja kayttoohjeen Muistioon.
cd /d "%~dp0"
start "" "%~dp0index.html"
start "" notepad "%~dp0OHJE.txt"
