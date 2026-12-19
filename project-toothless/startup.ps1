param([switch]$Remove)
$ErrorActionPreference = "Stop"
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "Project Toothless.lnk"
if ($Remove) {
    if (Test-Path $link) { Remove-Item -LiteralPath $link }
    return
}
$exe = Join-Path $PSScriptRoot ".venv\Scripts\pythonw.exe"
$entry = Join-Path $PSScriptRoot "main.pyw"
if (!(Test-Path $exe) -or !(Test-Path $entry)) { throw "Run setup first." }
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
$shortcut.TargetPath = $exe
$shortcut.Arguments = '"' + $entry + '"'
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Save()
Write-Host "Created $link"
