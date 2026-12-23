@for /f "delims=" %%G in ('git --exec-path') do @"%%G\..\..\..\bin\bash.exe" "%~dpn0" %*
