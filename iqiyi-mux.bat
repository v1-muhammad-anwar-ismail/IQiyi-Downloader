@echo off
call "%~dp0iqiyi-env.bat"
python "%IQ_ROOT%\iQIYI-Downloader-main\iqiyi.py" --mux-subs-only %*
