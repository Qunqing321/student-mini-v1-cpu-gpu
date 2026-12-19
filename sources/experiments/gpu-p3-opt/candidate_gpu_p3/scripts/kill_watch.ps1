Stop-Process -Id 10580,28664,3668,4240,33464 -Force -ErrorAction SilentlyContinue
Get-Process cmd,wsl -ErrorAction SilentlyContinue | Select-Object Id,StartTime
