@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Ambiente nao instalado. Veja o passo "Instalar" no README.md desta pasta.
  pause
  exit /b 1
)
start "Fornecedor A" cmd /k .venv\Scripts\python fornecedores\fornecedor.py A 6001 0.5
start "Fornecedor B" cmd /k .venv\Scripts\python fornecedores\fornecedor.py B 6002 1
start "Fornecedor C" cmd /k .venv\Scripts\python fornecedores\fornecedor.py C 6003 1.5
start "Fornecedor D" cmd /k .venv\Scripts\python fornecedores\fornecedor.py D 6004 2
start "Backend" cmd /k .venv\Scripts\python backend\app.py
start "Frontend" cmd /k .venv\Scripts\python -m http.server 8000 --bind 127.0.0.1 --directory frontend
timeout /t 3 >nul
start http://127.0.0.1:8000
