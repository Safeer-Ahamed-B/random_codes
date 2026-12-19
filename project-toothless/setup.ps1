$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Invoke-Checked {
    param([string]$Program, [string[]]$Parameters)
    & $Program @Parameters
    if ($LASTEXITCODE -ne 0) { throw "Setup stopped at $Program $Parameters" }
}
if (!(Test-Path .\.venv\Scripts\python.exe)) {
    Invoke-Checked "py" @("-3.11", "-m", "venv", ".venv")
}
$python = ".\.venv\Scripts\python.exe"
Invoke-Checked $python @("-m","pip","install","--upgrade","pip")
Invoke-Checked $python @("-m","pip","install","-r","requirements.txt")
Invoke-Checked $python @("-m","pip","check")
Invoke-Checked $python @("-m","unittest","-v")
Invoke-Checked "ollama" @("pull","qwen2.5:7b")
Invoke-Checked $python @("prepare_models.py")
Write-Host 'Next run .\.venv\Scripts\python.exe enroll_voice.py'
