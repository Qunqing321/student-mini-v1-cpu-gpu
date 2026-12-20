$p = Start-Process -FilePath cmd.exe -ArgumentList '/c','D:\student-mini-v1-gpu-resign\scripts\start_lint.bat' -WindowStyle Hidden -PassThru
Write-Output $p.Id
Start-Sleep -Seconds 3
Get-Process -Id $p.Id -ErrorAction SilentlyContinue | Select-Object Id,ProcessName
