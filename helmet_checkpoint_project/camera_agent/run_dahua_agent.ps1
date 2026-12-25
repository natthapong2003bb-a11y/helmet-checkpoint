$ErrorActionPreference = "Stop"

$agentDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$secretPath = Join-Path (Join-Path $env:LOCALAPPDATA "HelmetCheckpoint") "camera-agent-secrets.xml"
$logDir = Join-Path $agentDir "logs"
$logPath = Join-Path $logDir "camera-agent.log"
$serverUrl = "https://helmet-checkpoint-v2.onrender.com"
$cameraId = "CAM_01"
$cooldown = "10"

New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Convert-SecureStringToPlainText([Security.SecureString]$Value) {
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
}

function Write-AgentLog([string]$Message) {
    $stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -LiteralPath $logPath -Value "[$stamp] $Message" -Encoding UTF8
}

try {
    Write-AgentLog "Starting Camera Agent for $cameraId."

    if (-not (Test-Path $secretPath)) {
        throw "Credential file is missing. Run INSTALL_CAMERA_AGENT.bat once."
    }

    $secrets = Import-Clixml -LiteralPath $secretPath
    if (-not $secrets.CameraUsername -or
        -not $secrets.CameraPassword -or
        -not $secrets.AgentToken) {
        throw "Credential file is invalid. Run INSTALL_CAMERA_AGENT.bat again."
    }

    $venvPython = Join-Path $agentDir ".venv\Scripts\python.exe"
    $agentScript = Join-Path $agentDir "agent.py"
    $modelPath = Join-Path (Split-Path -Parent $agentDir) "helmet_checkpoint\data\model\best.pt"

    if (-not (Test-Path $venvPython)) {
        throw "Python virtual environment is missing. Run INSTALL_CAMERA_AGENT.bat again."
    }
    if (-not (Test-Path $agentScript)) {
        throw "agent.py is missing."
    }
    if (-not (Test-Path $modelPath)) {
        throw "best.pt model file is missing."
    }

    $cameraPassword = Convert-SecureStringToPlainText $secrets.CameraPassword
    $agentToken = Convert-SecureStringToPlainText $secrets.AgentToken

    # Use Dahua HTTP snapshot + Digest Auth instead of embedding credentials in an RTSP URL.
    $env:SERVER_URL = $serverUrl
    $env:CAMERA_ID = $cameraId
    $env:CAMERA_MODE = "dahua_snapshot"
    $env:CAMERA_USERNAME = [string]$secrets.CameraUsername
    $env:CAMERA_PASSWORD = $cameraPassword
    $env:CAMERA_AGENT_TOKEN = $agentToken
    $env:EVENT_COOLDOWN = $cooldown
    $env:CAMERA_POLL_INTERVAL = "0.16"
    $env:PREVIEW_INTERVAL = "0.15"
    $env:MODEL_PATH = $modelPath
    $env:OPENCV_FFMPEG_CAPTURE_OPTIONS = "rtsp_transport;tcp"

    Write-AgentLog "Launching Python agent."
    # Native Python stderr is surfaced as PowerShell ErrorRecords. Keep the
    # full traceback in the log instead of aborting the pipeline on its first line.
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $venvPython -u $agentScript 2>&1 | ForEach-Object {
            Add-Content -LiteralPath $logPath -Value $_.ToString() -Encoding UTF8
        }
        $agentExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
    Write-AgentLog "Python agent exited with code $agentExitCode."
    if ($agentExitCode -ne 0) {
        exit $agentExitCode
    }
}
catch {
    Write-AgentLog ("ERROR: " + ($_ | Out-String).Trim())
    exit 1
}
finally {
    Remove-Item Env:CAMERA_MODE -ErrorAction SilentlyContinue
    Remove-Item Env:CAMERA_USERNAME -ErrorAction SilentlyContinue
    Remove-Item Env:CAMERA_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:CAMERA_AGENT_TOKEN -ErrorAction SilentlyContinue
    Remove-Item Env:SERVER_URL -ErrorAction SilentlyContinue
    Remove-Item Env:CAMERA_ID -ErrorAction SilentlyContinue
    Remove-Item Env:EVENT_COOLDOWN -ErrorAction SilentlyContinue
    Remove-Item Env:CAMERA_POLL_INTERVAL -ErrorAction SilentlyContinue
    Remove-Item Env:PREVIEW_INTERVAL -ErrorAction SilentlyContinue
    Remove-Item Env:MODEL_PATH -ErrorAction SilentlyContinue
    $cameraPassword = $null
    $agentToken = $null
    $secrets = $null
}
