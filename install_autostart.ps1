# Makes Show Me Once start hidden every time you log in to Windows, and starts it now.
# Undo with uninstall_autostart.ps1.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $here ".venv\Scripts\pythonw.exe"
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "Show Me Once.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = "smo.py background"
$shortcut.WorkingDirectory = $here
$shortcut.Description = "Show Me Once: F8 to record, F8 again and the robot repeats it"
$shortcut.Save()

Start-Process -FilePath $pythonw -ArgumentList "smo.py background" -WorkingDirectory $here
Write-Output "Auto-start installed at $link and Show Me Once is running."
