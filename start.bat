@echo off
echo ========================================
echo   DOOMSDAY TRACKER API
echo   With Prediction System ^& Scheduler
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo ERROR: Virtual environment not found!
    echo Please run: python -m venv venv
    echo Then run: venv\Scripts\activate.bat
    echo Then run: pip install -r requirements.txt
    pause
    exit /b 1
)

REM Activate virtual environment
echo [1/3] Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if activation was successful
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo [2/3] Virtual environment activated
echo.
echo [3/3] Starting Doomsday API with integrated scheduler...
echo.
echo Components starting:
echo   - API Server (Flask on port 5000)
echo   - Background Scheduler (35+ jobs)
echo   - Stock Data Collection (every 6 hours)
echo   - Prediction Generation (daily 8 AM UTC + startup)
echo   - Forecast Accuracy Tracking
echo   - Correlation Updates (weekly)
echo.
echo API will be available at: http://localhost:5000/api/v1
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

REM Start the application (includes both API and scheduler)
python main.py

REM If python exits, show error
if errorlevel 1 (
    echo.
    echo ERROR: Application exited with error code %errorlevel%
    pause
)
