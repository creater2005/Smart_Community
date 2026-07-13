param(
    [string]$Mode = "--gui",
    [string]$Distro = $env:DEMO05_WSL_DISTRO
)

$ErrorActionPreference = "Stop"

function ConvertTo-WslMountPath {
    param([Parameter(Mandatory = $true)][string]$WindowsPath)

    $ResolvedPath = (Resolve-Path $WindowsPath).Path
    if ($ResolvedPath -match "^([A-Za-z]):\\(.*)$") {
        $Drive = $Matches[1].ToLowerInvariant()
        $Tail = $Matches[2] -replace "\\", "/"
        return "/mnt/$Drive/$Tail"
    }

    throw "Only drive-letter paths can be converted automatically: $ResolvedPath"
}

function Quote-Bash {
    param([Parameter(Mandatory = $true)][string]$Value)

    return "'" + ($Value -replace "'", "'\''") + "'"
}

if (-not $Distro) {
    $Distro = "Ubuntu"
}

$Wsl = Get-Command wsl.exe -ErrorAction SilentlyContinue
if (-not $Wsl) {
    Write-Host "WSL was not found. Run scripts\enable-wsl2-docker-prereqs.cmd first, then restart Windows."
    exit 1
}

$InstalledDistros = @(& $Wsl.Source -l -q 2>$null | ForEach-Object {
    ($_ -replace "`0", "").Trim()
} | Where-Object { $_ })

if ($InstalledDistros -notcontains $Distro) {
    Write-Host "Ubuntu WSL is not ready."
    Write-Host "Install it with:"
    Write-Host "  wsl --install -d Ubuntu"
    Write-Host "Then open Ubuntu once to create the Linux user, and run this command again."
    Write-Host ""
    Write-Host "If your distro name is not Ubuntu, set DEMO05_WSL_DISTRO before running this script."
    exit 1
}

$PreviousPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $Wsl.Source -d $Distro -- test -d /mnt/wslg 2>$null
$WslgExitCode = $LASTEXITCODE
$ErrorActionPreference = $PreviousPreference

if ($WslgExitCode -ne 0) {
    Write-Host "WSLg is not available in $Distro. Update WSL or restart Windows, then retry."
    exit 1
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = (Resolve-Path (Join-Path $ScriptDir "..")).Path
$RepoRootWsl = ConvertTo-WslMountPath $RepoRoot

$RepoRootWslQuoted = Quote-Bash $RepoRootWsl
$ErrorActionPreference = "Continue"
& $Wsl.Source -d $Distro -- bash -lc "test -d $RepoRootWslQuoted" 2>$null
$RepoExitCode = $LASTEXITCODE
$ErrorActionPreference = $PreviousPreference

if ($RepoExitCode -ne 0) {
    Write-Host "Could not access the workspace path from WSL: $RepoRootWsl"
    exit 1
}

$ModeQuoted = Quote-Bash $Mode
$RunCommand = "cd $RepoRootWslQuoted && chmod +x scripts/docker-run-wslg.sh && ./scripts/docker-run-wslg.sh $ModeQuoted"

$ErrorActionPreference = "Continue"
& $Wsl.Source -d $Distro -- bash -lc $RunCommand
$RunExitCode = $LASTEXITCODE
$ErrorActionPreference = $PreviousPreference
exit $RunExitCode
