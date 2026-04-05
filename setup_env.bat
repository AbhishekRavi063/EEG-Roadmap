@echo off
echo ====================================================
echo   EMOTIV BCI COURSE - Environment Setup
echo ====================================================
echo.
echo Step 1: Creating a virtual environment (.venv)...
python -m venv .venv

echo.
echo Step 2: Activating the virtual environment...
call .venv\Scripts\activate.bat

echo.
echo Step 3: Upgrading pip...
python -m pip install --upgrade pip

echo.
echo Step 4: Installing all required Data Science and BCI libraries...
pip install -r requirements.txt

echo.
echo ====================================================
echo   SETUP COMPLETE!
echo ====================================================
echo You can now run any of the python scripts perfectly.
echo Make sure you followed the instructions to rename 
echo .env.example to .env and added your Emotiv API keys!
echo.
pause
