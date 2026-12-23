@echo off
chcp 65001 >nul
title 무달 & 친구들 PC 펫
cd /d "%~dp0"

rem --- Python 찾기 (py 런처 우선, 없으면 python) ---
set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"

%PY% --version >nul 2>nul
if errorlevel 1 (
  echo [친구들] Python 3.10 이상이 필요합니다. https://www.python.org/downloads/ 에서 설치해 주세요.
  echo          설치할 때 "Add python.exe to PATH"를 꼭 체크해 주세요.
  pause
  exit /b 1
)

rem --- PyQt6 설치 확인 ---
%PY% -c "import PyQt6" >nul 2>nul
if errorlevel 1 (
  echo [친구들] 처음 실행이네요. 필요한 패키지(PyQt6)를 설치합니다...
  %PY% -m pip install --upgrade pip
  %PY% -m pip install "PyQt6>=6.5"
  if errorlevel 1 (
    echo [친구들] 패키지 설치에 실패했습니다. 인터넷 연결을 확인해 주세요.
    pause
    exit /b 1
  )
)

rem --- 가능하면 콘솔 창 없이(pythonw) 실행 ---
where pythonw >nul 2>nul
if not errorlevel 1 (
  start "" pythonw "%~dp0friends_pet.py"
  exit /b 0
)
start "" %PY% "%~dp0friends_pet.py"
exit /b 0
