@echo off
chcp 65001 >nul
rem MyAcademy: inicia o programa que está na mesma pasta deste arquivo.
rem Coloque este .bat ao lado do myacademy.py e dê um duplo clique.
title MyAcademy
cd /d "%~dp0"

if not exist "myacademy.py" (
    echo.
    echo  Não encontrei o myacademy.py nesta pasta:
    echo  %CD%
    echo.
    echo  Coloque este arquivo .bat na mesma pasta do myacademy.py.
    echo.
    pause
    exit /b 1
)

rem procura o Python: primeiro o "py" (instalador oficial), depois o "python"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo  Python não encontrado.
    echo  Instale em https://www.python.org/downloads/ e marque a opção
    echo  "Add python.exe to PATH" durante a instalação.
    echo.
    pause
    exit /b 1
)

%PY% myacademy.py %*
if errorlevel 1 (
    echo.
    echo  O MyAcademy foi encerrado com erro. Leia a mensagem acima.
    echo.
    pause
)
