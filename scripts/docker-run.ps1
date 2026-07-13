param(
    [string]$Image = "demo05-ros2-gpu:humble-cu118",
    [switch]$Gui,
    [switch]$FullGui,
    [switch]$RvizOnly,
    [switch]$CheckOnly,
    [switch]$RenderCheck,
    [switch]$CpuAi,
    [string[]]$Command
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

function Resolve-DockerCli {
    $Command = Get-Command docker -ErrorAction SilentlyContinue
    if ($Command) {
        return $Command.Source
    }

    $DefaultPath = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"
    if (Test-Path $DefaultPath) {
        return $DefaultPath
    }

    return $null
}

$Docker = Resolve-DockerCli
if (-not $Docker) {
    throw "Docker CLI was not found. Install Docker Desktop for Windows, enable the WSL 2 backend, then retry."
}

Set-Location $RepoRoot
New-Item -ItemType Directory -Force "$RepoRoot\run_logs" | Out-Null
New-Item -ItemType Directory -Force "$RepoRoot\yolo_output" | Out-Null

$EnvArgs = @(
    "--env", "DEMO05_WORKSPACE=/demo05_ros2_ws",
    "--env", "NVIDIA_VISIBLE_DEVICES=all",
    "--env", "NVIDIA_DRIVER_CAPABILITIES=compute,utility,graphics,display,video",
    "--env", "YOLO_DEVICE=0",
    "--env", "PADDLEOCR_USE_GPU=true",
    "--env", "PADDLEOCR_GPU_ID=0",
    "--env", "QT_X11_NO_MITSHM=1",
    "--env", "YOLO_CONFIG_DIR=/tmp",
    "--env", "MPLCONFIGDIR=/tmp/matplotlib",
    "--env", "GAZEBO_MODEL_DATABASE_URI="
)

if ($CpuAi) {
    $EnvArgs += @(
        "--env", "YOLO_DEVICE=cpu",
        "--env", "PADDLEOCR_USE_GPU=false"
    )
}

if ($RenderCheck) {
    $EnvArgs += @(
        "--env", "DEMO05_XVFB=0",
        "--env", "GUI=false",
        "--env", "RVIZ=false",
        "--env", "DISPLAY=host.docker.internal:0.0"
    )
} elseif ($FullGui) {
    $EnvArgs += @(
        "--env", "DEMO05_XVFB=0",
        "--env", "GUI=true",
        "--env", "RVIZ=true",
        "--env", "DISPLAY=host.docker.internal:0.0"
    )
} elseif ($Gui) {
    $EnvArgs += @(
        "--env", "DEMO05_XVFB=0",
        "--env", "GUI=true",
        "--env", "RVIZ=false",
        "--env", "DISPLAY=host.docker.internal:0.0"
    )
} elseif ($RvizOnly) {
    $EnvArgs += @(
        "--env", "DEMO05_XVFB=0",
        "--env", "GUI=false",
        "--env", "RVIZ=true",
        "--env", "DISPLAY=host.docker.internal:0.0"
    )
} elseif ($CheckOnly) {
    $EnvArgs += @(
        "--env", "DEMO05_XVFB=0",
        "--env", "GUI=false",
        "--env", "RVIZ=false"
    )
} else {
    $EnvArgs += @(
        "--env", "DEMO05_XVFB=1",
        "--env", "GUI=false",
        "--env", "RVIZ=false"
    )
}

if ($CheckOnly) {
    $ContainerCommand = @("gpu-check")
} elseif ($RenderCheck) {
    $ContainerCommand = @("bash", "-lc", "glxinfo -B 2>/dev/null | egrep 'OpenGL vendor|OpenGL renderer|Accelerated' || glxinfo -B")
} elseif ($Command -and $Command.Count -gt 0) {
    $ContainerCommand = $Command
} else {
    $ContainerCommand = @("bash", "scripts/start_smart_community.sh")
}

$TtyArgs = @()
if (-not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected) {
    $TtyArgs = @("-it")
}

& $Docker run --rm `
    @TtyArgs `
    --gpus all `
    --shm-size 2g `
    --name demo05_ros2_gpu `
    @EnvArgs `
    --volume "$RepoRoot\run_logs:/demo05_ros2_ws/run_logs" `
    --volume "$RepoRoot\yolo_output:/demo05_ros2_ws/yolo_output" `
    $Image `
    @ContainerCommand
