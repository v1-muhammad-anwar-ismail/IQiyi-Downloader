@echo off
set "IQ_ROOT=%~dp0"
if "%IQ_ROOT:~-1%"=="\" set "IQ_ROOT=%IQ_ROOT:~0,-1%"
set "RE_DIR=%IQ_ROOT%\N_m3u8DL-RE_v0.6.0-beta_win-x64_20260629"
set "PATH=%IQ_ROOT%;%RE_DIR%;%PATH%"
set "FFMPEG_PATH=%IQ_ROOT%\ffmpeg.exe"
set "MKVMERGE_PATH=%IQ_ROOT%\mkvmerge.exe"
set "N_M3U8DL_RE_PATH=%RE_DIR%\N_m3u8DL-RE.exe"
