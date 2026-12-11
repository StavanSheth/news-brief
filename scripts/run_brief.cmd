@echo off
rem Run the News Brief headless with the Claude CLI bundled in the VS Code extension.
rem Usage: scripts\run_brief.cmd morning|night|test
rem Called by Windows Task Scheduler (tasks "NewsBrief-Morning" 06:30 and "NewsBrief-Night" 19:00).
setlocal
set "REPO=%~dp0.."
cd /d "%REPO%"
if not exist logs mkdir logs

rem Newest extension folder wins (the folder name changes on every extension update).
set "CLAUDE="
for /f "delims=" %%D in ('dir /b /ad /on "%USERPROFILE%\.vscode\extensions\anthropic.claude-code-*" 2^>nul') do (
  if exist "%USERPROFILE%\.vscode\extensions\%%D\resources\native-binary\claude.exe" set "CLAUDE=%USERPROFILE%\.vscode\extensions\%%D\resources\native-binary\claude.exe"
)
if not defined CLAUDE (
  echo claude.exe not found under %USERPROFILE%\.vscode\extensions >> "logs\run_brief_errors.log"
  exit /b 1
)

for /f %%T in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HHmm"') do set "STAMP=%%T"
set "LOG=logs\%STAMP%-%1.log"

if /i "%1"=="test" (
  set "PROMPT=Run .venv\Scripts\python -X utf8 scripts\check_deps.py and reply with one line: the ok value and the Claude CLI working directory."
) else (
  set "PROMPT=/news-brief %1"
)

"%CLAUDE%" -p "%PROMPT%" --model sonnet ^
  --allowedTools "Bash" "PowerShell" "Read" "Write" "Edit" "Glob" "Grep" "Agent" "WebSearch" "WebFetch" "Skill" "TodoWrite" ^
  "mcp__claude-artifacts" "mcp__claude_ai_Google_Drive" ^
  > "%LOG%" 2>&1
echo exit code %ERRORLEVEL% >> "%LOG%"
endlocal
