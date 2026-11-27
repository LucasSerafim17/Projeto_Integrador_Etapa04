@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente virtual nao encontrado nesta pasta.
  echo Execute primeiro:
  echo     py -m venv .venv
  echo     .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)
if not exist ".env" (
  echo O arquivo .env ainda nao existe.
  echo Se voce ja tem um .env com credenciais AWS, coloque-o nesta pasta.
  echo Veja .env.example e INTEGRACAO_MYSQL.md para configurar o MySQL.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run app.py
endlocal
