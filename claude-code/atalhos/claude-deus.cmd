@echo off
rem Modo deus: orquestrador + equipe menor.
setlocal
claude --agent orquestrador --permission-mode auto --settings "%USERPROFILE%\.claude\empresa-settings.json" %*
endlocal
