@echo off
call "%~dp0iqiyi-env.bat"
pushd "%IQ_ROOT%\Subtitle-Downloader-main"
python subtitle_downloader.py %*
set "ERR=%ERRORLEVEL%"
popd
exit /b %ERR%
