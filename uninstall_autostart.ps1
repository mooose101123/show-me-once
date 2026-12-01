# Stops Show Me Once and removes it from Windows start-up.
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "Show Me Once.lnk"
if (Test-Path $link) { Remove-Item $link }
Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe'" |
    Where-Object { $_.CommandLine -like "*smo.py background*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Write-Output "Show Me Once stopped and removed from start-up."
