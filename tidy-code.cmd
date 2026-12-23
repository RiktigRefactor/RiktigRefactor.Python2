@for /f "delims=" %%G in ('git --exec-path') do @call "%%G\..\..\..\bin\bash.exe" "%~dpn0" %*
