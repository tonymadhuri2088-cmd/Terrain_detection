@echo off
cd /d "%~dp0"
python preflight.py
if errorlevel 1 (echo Fix the problems above, then run again. & pause & exit /b 1)
echo Starting the demo at http://localhost:8501 ...
python -m streamlit run demo_app.py
