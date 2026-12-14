@echo off
cd /d "%~dp0"
py -3 -m unittest discover -s tests -v || goto fail
py -3 scripts/registry.py fetch || goto fail
py -3 scripts/registry.py build || goto fail
type LISTS\stats.txt
pause
exit /b 0
:fail
echo Refresh failed. Check Python 3.10 or newer and curl.
pause
exit /b 1
