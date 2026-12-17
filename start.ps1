$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Khong tao duoc Python venv' }
}
& '.venv\Scripts\python.exe' -m pip install -r backend/requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Khong cai duoc dependencies' }
if (-not (Test-Path 'backend\.env')) {
    & '.venv\Scripts\python.exe' tools/configure.py
    if ($LASTEXITCODE -ne 0) { throw 'Khong tao duoc cau hinh' }
}
& '.venv\Scripts\python.exe' backend/app.py
