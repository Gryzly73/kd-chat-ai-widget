@echo off
echo Clearing pip cache and reinstalling dependencies...
echo.

echo Clearing pip cache...
pip cache purge

echo.
echo Uninstalling uvloop if installed...
pip uninstall uvloop -y

echo.
echo Installing dependencies for Windows...
pip install -r requirements.txt

echo.
echo Dependencies installed successfully!
echo You can now run tests with: pytest tests/services/test_ai_service.py -v
pause

