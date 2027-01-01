param(
    [string]$EngineRoot = $env:UE_ROOT,
    [ValidateRange(20, 144)][int]$Fps = 30,
    [switch]$Capture
)
$ErrorActionPreference = 'Stop'
if (!$EngineRoot) { $EngineRoot = 'C:\Program Files\Epic Games\UE_5.9' }
$Editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$Root = Split-Path $PSScriptRoot
$Project = Join-Path $Root 'unreal\SpaceFighter\SpaceFighter.uproject'
$Log = Join-Path $Root "build\flight-$Fps.log"
New-Item -ItemType Directory -Force (Split-Path $Log) | Out-Null
$UserDir = Join-Path $Root "build\flight-user-$Fps"
$RenderArgs = @('-nullrhi')
if ($Capture) {
    $Shots = Join-Path $Root "build\review\flight-$Fps"
    $RenderArgs = @('-RenderOffscreen', '-ResX=1600', '-ResY=900', '-FlightShots', "-SelfReviewOut=$Shots")
}
& $Editor $Project /Game/Maps/MissionOne -game -unattended "-UserDir=$UserDir" @RenderArgs -nosound -nosplash -NoLiveCoding -UseFixedTimeStep "-FPS=$Fps" -SelfReview -SelfReviewSuite=flight "-abslog=$Log"
$Code = $LASTEXITCODE
$Results = Select-String -Path $Log -Pattern 'LogTemp: .*FlightCheck '
$Results | ForEach-Object { Write-Output $_.Line }
if ($Code -ne 0 -or !($Results -match 'FlightCheck PASS') -or ($Results -match 'FlightCheck FAIL')) {
    throw "Flight check failed. See $Log"
}
