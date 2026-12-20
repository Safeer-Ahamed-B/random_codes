$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
& "..\.venv\Scripts\python.exe" install.py
if ($LASTEXITCODE -ne 0) { throw "Installation did not complete." }
