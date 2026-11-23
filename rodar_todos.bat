@echo off
REM Roda todos os relatorios do mes anterior. Use este arquivo no Agendador de Tarefas.
REM Deve ficar na RAIZ do projeto (ao lado de pyproject.toml).
cd /d "%~dp0"
".venv\Scripts\relatorios.exe" todos
exit /b %ERRORLEVEL%
