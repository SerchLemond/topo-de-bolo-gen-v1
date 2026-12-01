@echo off
setlocal
rem ================================================================
rem  Constroi o programa (pasta dist\TopoDeBolo) e, se o Inno Setup
rem  estiver instalado, o instalador (saida_instalador\TopoDeBolo-Instalador.exe).
rem  Rode com duplo clique, no Windows, com o Python instalado.
rem ================================================================
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Nao encontrei o Python. Instale o Python 3.10 ou mais novo em python.org, marcando "Add Python to PATH".
  goto :fim
)

echo.
echo [1/5] Preparando o ambiente de construcao...
if not exist ".venv-build\Scripts\activate.bat" python -m venv .venv-build
if errorlevel 1 goto :falhou
call ".venv-build\Scripts\activate.bat"
python -m pip install --upgrade pip >nul
pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :falhou

echo.
echo [2/5] Gerando o programa (demora alguns minutos)...
if exist "dist\TopoDeBolo" rmdir /s /q "dist\TopoDeBolo"
pyinstaller --noconfirm --distpath dist --workpath build empacotar\TopoDeBolo.spec
if errorlevel 1 goto :falhou

echo.
echo [3/5] Copiando temas, fontes e configuracao para junto do programa...
xcopy /E /I /Y /Q temas "dist\TopoDeBolo\temas" >nul
xcopy /E /I /Y /Q fontes "dist\TopoDeBolo\fontes" >nul
xcopy /E /I /Y /Q fontes_sugeridas "dist\TopoDeBolo\fontes_sugeridas" >nul
copy /Y config.json "dist\TopoDeBolo\config.json" >nul

echo.
echo [4/5] Testando o programa gerado...
if exist "dist\TopoDeBolo\autoteste.txt" del "dist\TopoDeBolo\autoteste.txt"
start /wait "" "dist\TopoDeBolo\TopoDeBolo.exe" --autoteste
if not exist "dist\TopoDeBolo\autoteste.txt" goto :falhou_teste
type "dist\TopoDeBolo\autoteste.txt"
echo.
findstr /c:"janela: ok" "dist\TopoDeBolo\autoteste.txt" >nul
if errorlevel 1 goto :falhou_teste
del "dist\TopoDeBolo\autoteste.txt"

echo.
echo [5/5] Criando o instalador...
set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" goto :sem_inno
"%ISCC%" empacotar\TopoDeBolo.iss
if errorlevel 1 goto :falhou
echo.
echo PRONTO! O instalador esta em: saida_instalador\TopoDeBolo-Instalador.exe
goto :fim

:sem_inno
echo.
echo O programa esta pronto em dist\TopoDeBolo (da para abrir TopoDeBolo.exe de la),
echo mas nao encontrei o Inno Setup, entao o instalador nao foi criado.
echo Para instalar o Inno Setup (gratuito):  winget install JRSoftware.InnoSetup
echo Depois rode este arquivo de novo.
goto :fim

:falhou_teste
echo.
echo O programa foi gerado, mas o teste dele FALHOU. Veja a pasta dist\TopoDeBolo e o arquivo registro_de_erros.txt, se existir.
goto :fim

:falhou
echo.
echo ALGO DEU ERRADO. Leia as mensagens acima (ou copie e mande para quem esta ajudando).

:fim
echo.
pause
