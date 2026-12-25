$ErrorActionPreference = "Stop"

function Read-SecureText([string]$Prompt) {
    return Read-Host $Prompt -AsSecureString
}

function Encode-UrlPart([string]$Value) {
    return [Uri]::EscapeDataString($Value)
}

$agentDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $agentDir
$localAppData = [Environment]::GetFolderPath("LocalApplicationData")
if ([string]::IsNullOrWhiteSpace($localAppData) -or -not (Test-Path $localAppData)) {
    throw "Windows LocalAppData folder was not found for the current user."
}
$secretDirectory = Join-Path $localAppData "HelmetCheckpoint"
New-Item -ItemType Directory -Force -Path $secretDirectory | Out-Null
$secretPath = Join-Path $secretDirectory "camera-agent-secrets.xml"

# Verify this user can write credentials here before installing large packages.
$writeProbe = Join-Path $secretDirectory (".write-test-" + [Guid]::NewGuid().ToString("N") + ".tmp")
try {
    [System.IO.File]::WriteAllText($writeProbe, "ok")
}
catch {
    throw "Windows denied write access to the credential folder: $secretDirectory. Run this installer from the same signed-in Windows account without switching to another administrator account."
}
finally {
    Remove-Item -LiteralPath $writeProbe -Force -ErrorAction SilentlyContinue
}
$taskName = "HelmetCheckpoint-CameraAgent"
$serverUrl = "https://helmet-checkpoint-v2.onrender.com"
$cameraId = "CAM_01"
$cooldown = "10"
$modelPath = Join-Path $projectRoot "helmet_checkpoint\data\model\best.pt"

Write-Host ""
Write-Host "Helmet Checkpoint - One-time Camera Agent Setup" -ForegroundColor Cyan
Write-Host "This setup is for ONE Windows computer on the same LAN as the Dahua camera."
Write-Host "Other computers only need a web browser. They do not need this installation."
Write-Host ""

$pythonExe = $null
$pythonVersion = $null

# Prefer the Python launcher so per-user installations are found even when
# the elevated PowerShell session does not inherit the user's PATH.
$pyLauncher = Get-Command py -ErrorAction SilentlyContinue
if ($pyLauncher) {
    foreach ($requestedVersion in @("3.11", "3.10")) {
        try {
            $candidate = (& $pyLauncher.Source "-$requestedVersion" -c "import sys; print(sys.executable)" 2>$null | Select-Object -First 1)
            if ($LASTEXITCODE -eq 0 -and $candidate -and (Test-Path -LiteralPath $candidate.Trim())) {
                $candidate = $candidate.Trim()
                $detected = (& $candidate -c "import sys; print('{}.{}'.format(sys.version_info.major, sys.version_info.minor))" 2>$null | Select-Object -First 1)
                if ($LASTEXITCODE -eq 0 -and $detected -eq $requestedVersion) {
                    $pythonExe = $candidate
                    $pythonVersion = $detected
                    break
                }
            }
        }
        catch {
            # Try the next supported interpreter.
        }
    }
}

# Fall back to PATH and the standard per-user install location.
if (-not $pythonExe) {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        $candidate = $pythonCommand.Source
        try {
            $detected = (& $candidate -c "import sys; print('{}.{}'.format(sys.version_info.major, sys.version_info.minor))" 2>$null | Select-Object -First 1)
            if ($LASTEXITCODE -eq 0 -and $detected -in @("3.10", "3.11")) {
                $pythonExe = $candidate
                $pythonVersion = $detected
            }
        }
        catch {
        }
    }
}

if (-not $pythonExe) {
    $localPython = Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"
    if (Test-Path -LiteralPath $localPython) {
        $pythonExe = $localPython
        $pythonVersion = (& $pythonExe -c "import sys; print('{}.{}'.format(sys.version_info.major, sys.version_info.minor))" 2>$null | Select-Object -First 1)
    }
}

if (-not $pythonExe -or $pythonVersion -notin @("3.10", "3.11")) {
    throw "Python 3.10 or 3.11 is required. Detected version: $pythonVersion. Run this installer from the same Windows account that has Python installed."
}
Write-Host "Using Python $pythonVersion at $pythonExe" -ForegroundColor Green

if (-not (Test-Path $modelPath) -or (Get-Item $modelPath).Length -lt 1000000) {
    $modelDirectory = Split-Path -Parent $modelPath
    New-Item -ItemType Directory -Force -Path $modelDirectory | Out-Null
    if (Test-Path $modelPath) {
        Remove-Item -LiteralPath $modelPath -Force
    }
    $modelUrl = "https://raw.githubusercontent.com/natthapong2003bb-a11y/helmet-checkpoint/main/helmet_checkpoint_project/helmet_checkpoint/data/model/best.pt"
    Write-Host "Model file is missing or incomplete. Downloading best.pt..."
    Invoke-WebRequest -Uri $modelUrl -OutFile $modelPath -UseBasicParsing -TimeoutSec 180
}
if (-not (Test-Path $modelPath) -or (Get-Item $modelPath).Length -lt 1000000) {
    throw "Model file is missing or incomplete after download."
}

$venvPath = Join-Path $agentDir ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Creating Python virtual environment..."
    & $pythonExe -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create the Python virtual environment."
    }
}

Write-Host "Installing Python packages. This can take several minutes..."
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "Failed to upgrade pip."
}
& $venvPython -m pip install -r (Join-Path $agentDir "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    throw "Failed to install Python packages."
}

Write-Host ""
Write-Host "Enter the camera and Render credentials ONCE on this computer."
Write-Host "The password and token are saved using Windows user-level encryption."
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
    $cameraPassword.Length -eq 0 -or
    $agentToken.Length -eq 0) {
    throw "Camera username, camera password, and CAMERA_AGENT_TOKEN are required."
}

$secrets = [pscustomobject]@{
    CameraUsername = $cameraUsername
    CameraPassword = $cameraPassword
    AgentToken = $agentToken
    Subtype = $subtype
}
$tempSecretPath = Join-Path $secretDirectory ("camera-agent-secrets-" + $PID + ".tmp")
try {
    Remove-Item -LiteralPath $tempSecretPath -Force -ErrorAction SilentlyContinue
    $secrets | Export-Clixml -LiteralPath $tempSecretPath -Force
    if (-not (Test-Path $tempSecretPath) -or (Get-Item -LiteralPath $tempSecretPath).Length -lt 10) {
        throw "Windows did not create the encrypted credential file."
    }
    Move-Item -LiteralPath $tempSecretPath -Destination $secretPath -Force
    $savedSecrets = Import-Clixml -LiteralPath $secretPath
    if (-not $savedSecrets.CameraUsername -or -not $savedSecrets.CameraPassword -or -not $savedSecrets.AgentToken) {
        throw "Credential verification failed after saving."
    }
    $savedSecrets = $null
    try {
        (Get-Item -LiteralPath $secretPath).Attributes = "Hidden"
    }
    catch {
        Write-Host "Could not hide the local credential file; Windows encryption is still applied." -ForegroundColor Yellow
    }
}
catch {
    Remove-Item -LiteralPath $tempSecretPath -Force -ErrorAction SilentlyContinue
    throw "Could not save and verify encrypted credentials in the current Windows user's LocalAppData folder. $($_.Exception.Message)"
}

$runnerPath = Join-Path $agentDir "run_dahua_agent.ps1"
if (-not (Test-Path $runnerPath)) {
    throw "Missing run_dahua_agent.ps1."
}

$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $currentUser
$actionArgs = '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $runnerPath + '"'
$action = New-ScheduledTaskAction -Execute (Join-Path $PSHOME "powershell.exe") -Argument $actionArgs -WorkingDirectory $agentDir
$principal = New-ScheduledTaskPrincipal -UserId $currentUser -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 10 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)

try {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
}
catch {
}

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description "Helmet Checkpoint Dahua Camera Agent for CAM_01" -Force | Out-Null
Start-ScheduledTask -TaskName $taskName

Write-Host ""
Write-Host "Setup completed." -ForegroundColor Green
Write-Host "The Camera Agent has been registered to start automatically whenever this Windows user signs in."
Write-Host "The agent is being started now in the background."
Write-Host "Log file: $(Join-Path $agentDir 'logs\camera-agent.log')"
Write-Host "Do not delete this camera_agent folder or the credential file in your Windows LocalAppData HelmetCheckpoint folder."
Write-Host "Keep this computer powered on, signed in, connected to the same router as the camera, and prevent it from sleeping."
Write-Host ""
Write-Host "Other computers can now use the website without installing the Camera Agent."
