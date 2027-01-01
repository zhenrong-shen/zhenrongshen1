@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo  데스크톱 앱(.exe) 빌드 - 딱 한 번만 실행하면 됩니다
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [오류] Python이 설치되어 있지 않거나 PATH에 등록되지 않았습니다.
    echo https://www.python.org 에서 설치해주세요. ^("Add python.exe to PATH" 체크 필수^)
    pause
    exit /b 1
)

echo 필요한 패키지를 설치합니다...
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo.
    echo [오류] 패키지 설치에 실패했습니다.
    pause
    exit /b 1
)

echo.
echo .exe 파일을 만드는 중입니다. 수 분 정도 걸릴 수 있습니다...
python -m PyInstaller --noconfirm --onefile --windowed ^
  --name "채용공고리스크점검" ^
  --collect-all streamlit ^
  --hidden-import risk_checker ^
  --hidden-import risk_checker.analyzer ^
  --hidden-import risk_checker.ocr ^
  --hidden-import risk_checker.rules ^
  --add-data "app.py;." ^
  --add-data "risk_checker;risk_checker" ^
  desktop_app.py

if errorlevel 1 (
    echo.
    echo [오류] 빌드에 실패했습니다. 화면에 나온 에러 메시지 내용을 알려주시면
    echo 함께 원인을 찾아 고치겠습니다.
    pause
    exit /b 1
)

echo.
echo ============================================
echo  완료되었습니다!
echo  dist 폴더 안의 "채용공고리스크점검.exe" 파일을 원하는 위치로
echo  옮겨서 더블클릭으로 실행하시면 됩니다.
echo  ^(이 빌드 과정은 한 번만 하면 되고, 이후에는 .exe 파일만
echo    더블클릭하면 바로 실행됩니다^)
echo.
echo  만약 실행했을 때 창이 뜨지 않거나 바로 꺼진다면, .exe 파일을
echo  명령 프롬프트^(cmd^) 창에 드래그해서 넣고 엔터를 눌러 에러 메시지를
echo  확인한 뒤 알려주세요.
echo ============================================
pause
