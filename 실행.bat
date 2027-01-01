@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo  채용공고 근로자성 리스크 점검 프로그램
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [오류] Python이 설치되어 있지 않거나 PATH에 등록되지 않았습니다.
    echo https://www.python.org 에서 Python을 설치한 뒤 다시 실행해주세요.
    echo ^(설치 시 "Add python.exe to PATH" 체크 필수^)
    pause
    exit /b 1
)

where tesseract >nul 2>nul
if errorlevel 1 (
    echo [참고] Tesseract OCR이 설치되어 있지 않은 것 같습니다.
    echo 이미지 업로드^(OCR^) 기능을 쓰려면 아래에서 설치해주세요 ^(한국어 언어팩 포함 선택^):
    echo https://github.com/UB-Mannheim/tesseract/wiki
    echo.
    echo 텍스트 붙여넣기 기능만 쓰실 거라면 이 메시지는 무시하셔도 됩니다.
    echo.
)

echo 필요한 패키지를 확인/설치합니다. ^(처음 실행 시 시간이 걸릴 수 있습니다^)
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [오류] 패키지 설치에 실패했습니다.
    pause
    exit /b 1
)

echo.
echo 프로그램을 실행합니다. 잠시 후 브라우저가 자동으로 열립니다...
echo 프로그램을 종료하려면 이 창을 닫으면 됩니다.
echo.
python -m streamlit run app.py

pause
