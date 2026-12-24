$ErrorActionPreference = "Stop"

function Read-SecureText([string]$Prompt) {
    $secure = Read-Host $Prompt -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
        $secure.Dispose()
    }
}
function Encode-UrlPart([string]$Value) { return [Uri]::EscapeDataString($Value) }

$serverUrl = "https://helmet-checkpoint-v2.onrender.com"
$cameraId = "CAM_01"
$cooldown = "10"
Write-Host ""
Write-Host "Helmet Checkpoint - Dahua Camera Agent" -ForegroundColor Cyan
Write-Host "Camera: $cameraId | Server: $serverUrl"

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) { throw "ไม่พบ Python กรุณาติดตั้ง Python 3.10 หรือ 3.11 แล้วเปิด PowerShell ใหม่" }
$pythonVersion = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($pythonVersion -notin @("3.10", "3.11")) { throw "ต้องใช้ Python 3.10 หรือ 3.11 แต่ตรวจพบ $pythonVersion" }

$agentDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $agentDir
$modelPath = Join-Path (Split-Path -Parent $agentDir) "helmet_checkpoint\data\model\best.pt"

# If only the camera_agent folder was downloaded, fetch the model into the expected project path.
if (-not (Test-Path $modelPath)) {
    $modelDirectory = Split-Path -Parent $modelPath
    New-Item -ItemType Directory -Force -Path $modelDirectory | Out-Null
    $modelUrl = "https://raw.githubusercontent.com/natthapong2003bb-a11y/helmet-checkpoint/main/helmet_checkpoint_project/helmet_checkpoint/data/model/best.pt"
    Write-Host "ไม่พบไฟล์ best.pt กำลังดาวน์โหลดโมเดล AI..."
    Invoke-WebRequest -Uri $modelUrl -OutFile $modelPath -UseBasicParsing -TimeoutSec 120
}
if (-not (Test-Path $modelPath) -or (Get-Item $modelPath).Length -lt 1000000) {
    throw "ดาวน์โหลดหรืออ่านไฟล์โมเดล best.pt ไม่สำเร็จ กรุณาตรวจสอบการเชื่อมต่ออินเทอร์เน็ต"
}

$venvPython = Join-Path $agentDir ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "กำลังสร้าง Python Virtual Environment..."
    & python -m venv (Join-Path $agentDir ".venv")
    if ($LASTEXITCODE -ne 0) { throw "สร้าง Virtual Environment ไม่สำเร็จ" }
}
Write-Host "กำลังติดตั้ง Dependencies (อาจใช้เวลาสักครู่)..."
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "อัปเดต pip ไม่สำเร็จ" }
& $venvPython -m pip install -r (Join-Path $agentDir "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "ติดตั้ง Dependencies ไม่สำเร็จ" }

Write-Host ""
Write-Host "กรอกข้อมูลในเครื่องนี้เท่านั้น ห้ามส่งรหัสผ่านหรือ Token ในแชต"
$cameraUsername = Read-Host "Dahua camera username"
$cameraPassword = Read-SecureText "Dahua camera password"
$agentToken = Read-SecureText "CAMERA_AGENT_TOKEN จาก Render > Environment"
$subtype = Read-Host "RTSP stream subtype (0=Main Stream, 1=Sub Stream) [0]"
if ([string]::IsNullOrWhiteSpace($subtype)) { $subtype = "0" }
if ($subtype -notin @("0", "1")) { throw "Subtype ต้องเป็น 0 หรือ 1" }
if ([string]::IsNullOrWhiteSpace($cameraUsername) -or [string]::IsNullOrWhiteSpace($cameraPassword) -or [string]::IsNullOrWhiteSpace($agentToken)) {
    throw "Username, Password และ CAMERA_AGENT_TOKEN ต้องไม่ว่าง"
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
    Write-Host "กำลังเริ่ม Camera Agent สำหรับ $cameraId ..." -ForegroundColor Green
    Write-Host "กด Ctrl+C เพื่อหยุดระบบ"
    & $venvPython -u (Join-Path $agentDir "agent.py")
    if ($LASTEXITCODE -ne 0) { throw "Camera Agent หยุดทำงานด้วยรหัส $LASTEXITCODE" }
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
