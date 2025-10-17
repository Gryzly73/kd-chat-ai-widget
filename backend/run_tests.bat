@echo off
echo Installing dependencies for Windows...
pip install -r requirements.txt

echo.
echo Running tests...
pytest tests/services/test_ai_service.py -v

echo.
echo Running tests with coverage...
pytest --cov=app.services.ai_service tests/services/test_ai_service.py --cov-report=html

echo.
echo Test results saved to htmlcov/index.html
echo.
echo Note: For Linux/macOS, use: pip install -r requirements-linux.txt
pause
