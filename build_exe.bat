@echo off
chcp 65001 >nul
title 무달 & 친구들 PC 펫 - EXE 빌드
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"

%PY% --version >nul 2>nul
if errorlevel 1 (
  echo [친구들] Python 3.10 이상이 필요합니다. https://www.python.org/downloads/ 에서 설치해 주세요.
  pause
  exit /b 1
)

echo [1/3] 필요한 패키지(PyQt6, PyInstaller)를 확인합니다...
%PY% -m pip install --upgrade pip >nul 2>nul
%PY% -m pip install "PyQt6>=6.5" "pyinstaller>=6.0"
if errorlevel 1 (
  echo [친구들] 패키지 설치에 실패했습니다. 인터넷 연결을 확인해 주세요.
  pause
  exit /b 1
)

echo [2/3] MudalFriendsPet.exe 를 만드는 중입니다. (1~3분 정도 걸려요)
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name MudalFriendsPet ^
  --icon "assets\friends_icon.ico" ^
  --add-data "characters;characters" ^
  --add-data "sfx;sfx" ^
  --add-data "assets;assets" ^
  friends_pet.py
if errorlevel 1 (
  echo [친구들] 빌드에 실패했습니다. 위 오류 메시지를 확인해 주세요.
  pause
  exit /b 1
)

echo [3/3] 완료!  dist\MudalFriendsPet.exe  파일이 만들어졌습니다.
echo        이 파일 하나만 다른 PC에 복사해도 6총사가 함께 실행됩니다.
echo        새 친구를 추가하려면 characters 폴더를 exe 옆에 두거나, ^
echo        다시 빌드할 때 characters 폴더가 포함되게 해 주세요.
echo.
pause
