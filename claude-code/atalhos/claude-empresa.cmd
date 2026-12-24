@echo off
rem Modo empresa: diretor + equipe.
setlocal
set CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=2
set CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS=12
if exist "%USERPROFILE%\.claude\painel-empresa\.venv\Scripts\pythonw.exe" start "" "%USERPROFILE%\.claude\painel-empresa\.venv\Scripts\pythonw.exe" "%USERPROFILE%\.claude\painel-empresa\painel.pyw"
claude --agent diretor --permission-mode auto --settings "%USERPROFILE%\.claude\empresa-settings.json" %*
endlocal
