param(
    [string]$Image = "demo05-ros2-gpu:humble-cu118",
    [switch]$NoCache,
    [switch]$Fast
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

if ($Fast) {
    & $Docker image inspect $Image *> $null
    if ($LASTEXITCODE -eq 0) {
        $BaseImage = "$Image-fast-base"
        & $Docker tag $Image $BaseImage
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }

        $ArgsList = @(
            "build",
            "--progress=plain",
            "-t", $Image,
            "--build-arg", "BASE_IMAGE=$BaseImage",
            "-f", "docker/Dockerfile.fast-rebuild"
        )
        if ($NoCache) {
            $ArgsList += "--no-cache"
        }
        $ArgsList += "."

        Write-Host "Fast rebuilding $Image from existing dependency image $BaseImage"
        & $Docker @ArgsList
        exit $LASTEXITCODE
    }

    Write-Host "Fast rebuild requested, but $Image does not exist yet. Falling back to full build."
}

$ArgsList = @("build", "--progress=plain", "-t", $Image, "-f", "docker/Dockerfile")
if ($NoCache) {
    $ArgsList += "--no-cache"
}
$ArgsList += "."

Write-Host "Building $Image from $RepoRoot"
& $Docker @ArgsList
