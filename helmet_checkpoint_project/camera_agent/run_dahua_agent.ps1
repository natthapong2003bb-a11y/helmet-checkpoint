$ErrorActionPreference = "Stop"

function Read-SecureText([string]$Prompt) {
    $secure = Read-Host $Prompt -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
        $secure.Dispose()
    }
}

function Encode-UrlPart([string]$Value) {
    return [Uri]::EscapeDataString($Value)
}

$serverUrl = "https://helmet-checkpoint-v2.onrender.com"
$cameraId = "CAM_01"
$cooldown = "10"
$agentDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host ""
Write-Host "Helmet Checkpoint - Dahua Camera Agent" -ForegroundColor Cyan
Write-Host "Camera: $cameraId"
Write-Host "Server: $serverUrl"

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    throw "Python was not found. Install Python 3.10 or 3.11, then reopen this window."
}

$pythonVersion = & python -c "import sys; print('{}.{}'.format(sys.version_info.major, sys.version_info.minor))"
if ($LASTEXITCODE -ne 0) {
    throw "Could not read the Python version."
}
if ($pythonVersion -notin @("3.10", "3.11")) {
    throw "Python 3.10 or 3.11 is required. Detected version: $pythonVersion"
}

Set-Location $agentDir
$modelPath = Join-Path (Split-Path -Parent $agentDir) "helmet_checkpoint\data\model\best.pt"

# Download the model when the full project model folder is not present.
if (-not (Test-Path $modelPath)) {
    $modelDirectory = Split-Path -Parent $modelPath
    New-Item -ItemType Directory -Force -Path $modelDirectory | Out-Null
    $modelUrl = "https://raw.githubusercontent.com/natthapong2003bb-a11y/helmet-checkpoint/main/helmet_checkpoint_project/helmet_checkpoint/data/model/best.pt"
    Write-Host "Model file not found. Downloading best.pt..."
    Invoke-WebRequest -Uri $modelUrl -OutFile $modelPath -UseBasicParsing -TimeoutSec 180
}

if (-not (Test-Path $modelPath) -or (Get-Item $modelPath).Length -lt 1000000) {
    throw "Model download failed or best.pt is incomplete. Check your internet connection."
}

$venvPython = Join-Path $agentDir ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Creating Python virtual environment..."
    & python -m venv (Join-Path $agentDir ".venv")
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create the Python virtual environment."
    }
}

Write-Host "Installing Python dependencies. This may take several minutes..."
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "Failed to upgrade pip."
}

& $venvPython -m pip install -r (Join-Path $agentDir "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    throw "Failed to install Python dependencies."
}

Write-Host ""
Write-Host "Enter credentials only in this local window. Do not share them in chat."
$cameraUsername = Read-Host "Dahua camera username"
$cameraPassword = Read-SecureText "Dahua camera password"
$agentToken = Read-SecureText "CAMERA_AGENT_TOKEN from Render Environment"
$subtype = Read-Host "RTSP stream subtype: 0=Main Stream, 1=Sub Stream [0]"

if ([string]::IsNullOrWhiteSpace($subtype)) {
    $subtype = "0"
}
if ($subtype -notin @("0", "1")) {
    throw "RTSP subtype must be 0 or 1."
}
if ([string]::IsNullOrWhiteSpace($cameraUsername) -or
    [string]::IsNullOrWhiteSpace($cameraPassword) -or
    [string]::IsNullOrWhiteSpace($agentToken)) {
    throw "Camera username, camera password, and CAMERA_AGENT_TOKEN are required."
}

$encodedUser = Encode-UrlPart $cameraUsername
$encodedPassword = Encode-UrlPart $cameraPassword
$rtspUrl = "rtsp://" + $encodedUser + ":" + $encodedPassword + "@192.168.1.108:554/cam/realmonitor?channel=1&subtype=" + $subtype

$env:SERVER_URL = $serverUrl
$env:CAMERA_ID = $cameraId
$env:CAMERA_SOURCE = $rtspUrl
$env:CAMERA_AGENT_TOKEN = $agentToken
$env:EVENT_COOLDOWN = $cooldown
$env:MODEL_PATH = $modelPath
$env:OPENCV_FFMPEG_CAPTURE_OPTIONS = "rtsp_transport;tcp"

try {
    Write-Host ""
    Write-Host "Starting Camera Agent for $cameraId..." -ForegroundColor Green
    Write-Host "Press Ctrl+C to stop."
    & $venvPython -u (Join-Path $agentDir "agent.py")
    if ($LASTEXITCODE -ne 0) {
        throw "Camera Agent exited with code $LASTEXITCODE."
    }
}
finally {
    Remove-Item Env:CAMERA_SOURCE -ErrorAction SilentlyContinue
    Remove-Item Env:CAMERA_AGENT_TOKEN -ErrorAction SilentlyContinue
    Remove-Item Env:SERVER_URL -ErrorAction SilentlyContinue
    Remove-Item Env:CAMERA_ID -ErrorAction SilentlyContinue
    Remove-Item Env:EVENT_COOLDOWN -ErrorAction SilentlyContinue
    Remove-Item Env:MODEL_PATH -ErrorAction SilentlyContinue
    Remove-Item Env:OPENCV_FFMPEG_CAPTURE_OPTIONS -ErrorAction SilentlyContinue
    $cameraPassword = $null
    $agentToken = $null
    $rtspUrl = $null
}
