<#
.SYNOPSIS
    One-command setup, build, import, verify, and optional Shipping package for Space Fighter 3D on Windows 11.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -OpenEditor
    powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -Package -SelfReview
    powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -UeRoot "D:\Epic Games\UE_5.9" -Package
#>
param(
    [string]$UeRoot = "",
    [string]$PackageDir = "build\win64-package",
    [switch]$Package,
    [switch]$SelfReview,
    [switch]$OpenEditor,
    [switch]$SkipImport,
    [switch]$Published
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ProjectFile = Join-Path $RepoRoot "unreal\SpaceFighter\SpaceFighter.uproject"
$ArchiveDir = Join-Path $RepoRoot $PackageDir

function Resolve-Python {
    $candidates = @(
        @{ Exe = "python"; Args = @() },
        @{ Exe = "py"; Args = @("-3") }
    )
    foreach ($c in $candidates) {
        if (Get-Command $c.Exe -ErrorAction SilentlyContinue) {
            try {
                $ver = & $c.Exe @($c.Args) -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
                if ($LASTEXITCODE -eq 0 -and $ver) {
                    $parts = $ver.Trim().Split(".")
                    if ([int]$parts[0] -gt 3 -or ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 11)) {
                        return $c
                    }
                }
            } catch {}
        }
    }
    throw "Python 3.11+ not found in PATH. Install Python 3.11+ from python.org and enable 'Add python.exe to PATH'."
}

function Resolve-UeRoot {
    param([string]$Requested)
    $candidates = @()
    if ($Requested) { $candidates += $Requested }
    if ($env:UE_ROOT) { $candidates += $env:UE_ROOT }
    $candidates += @(
        "C:\Program Files\Epic Games\UE_5.9",
        "F:\Program Files\Epic Games\UE_5.9",
        "D:\Epic Games\UE_5.9",
        "C:\Epic Games\UE_5.9"
    )
    foreach ($dir in $candidates) {
        if ($dir -and (Test-Path (Join-Path $dir "Engine\Build\BatchFiles\Build.bat"))) {
            return (Resolve-Path $dir).Path
        }
    }
    throw "Could not locate Unreal Engine 5.9. Pass -UeRoot `"C:\Path\To\UE_5.9`" or set `$env:UE_ROOT."
}

function Invoke-Checked {
    param(
        [string]$Exe,
        [string[]]$Arguments,
        [string]$Label
    )
    Write-Host "`n==> $Label" -ForegroundColor Cyan
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Label failed with exit code $LASTEXITCODE"
    }
}

$Py = Resolve-Python
$PyExe = $Py.Exe
$PyArgs = $Py.Args
Write-Host "Using Python: $PyExe $($PyArgs -join ' ')"

$Ue = Resolve-UeRoot -Requested $UeRoot
$BuildBat = Join-Path $Ue "Engine\Build\BatchFiles\Build.bat"
$RunUatBat = Join-Path $Ue "Engine\Build\BatchFiles\RunUAT.bat"
$EditorCmd = Join-Path $Ue "Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$EditorExe = Join-Path $Ue "Engine\Binaries\Win64\UnrealEditor.exe"

if (-not (Test-Path $EditorCmd)) {
    throw "UnrealEditor-Cmd.exe not found at $EditorCmd"
}

$env:UE_ROOT = $Ue
$env:UE_EDITOR = $EditorCmd
Write-Host "Using Unreal Engine 5.9: $Ue"

# Soft check for Visual Studio 2022 C++ toolchain
$VsWhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
if (Test-Path $VsWhere) {
    $VsInstall = & $VsWhere -latest -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if (-not $VsInstall) {
        Write-Warning "Visual Studio C++ x64 build tools were not detected via vswhere.exe. UnrealBuildTool may fail unless 'Desktop development with C++' is installed."
    } else {
        Write-Host "Detected Visual Studio C++ tools: $VsInstall"
    }
} else {
    Write-Warning "vswhere.exe not found. Ensure Visual Studio 2022 with 'Desktop development with C++' and Windows 11 SDK is installed."
}

Push-Location $RepoRoot
try {
    # Ship count and factions come from fleet/catalog.py.
    $ShipCount = [int](& $PyExe @($PyArgs + @("-c", "from fleet.catalog import DESIGNS as d; print(len(d))")))
    $Factions = (& $PyExe @($PyArgs + @("-c", "from fleet.catalog import DESIGNS as d; print(*{s.faction for s in d.values()})"))) -split " "
    if ($LASTEXITCODE -ne 0 -or $ShipCount -lt 1) { throw "Could not read fleet/catalog.py" }

    $UsePublished = $false
    if ($Published) {
        $PubCount = (Get-ChildItem (Join-Path $RepoRoot "build\published") -Filter "ship.json" -Recurse -ErrorAction SilentlyContinue).Count
        if ($PubCount -gt 0) {
            $UsePublished = $true
            Write-Host "Using $PubCount published ship packages from build\published"
        } else {
            Write-Warning "-Published specified, but no ship.json files found under build\published; falling back to python -m fleet."
        }
    }

    if (-not $SkipImport -and -not $UsePublished) {
        # 1. Build all portable GLB ship packages (stdlib-only, no Blender required)
        Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + @("-m", "fleet")) -Label "Build $ShipCount portable ship packages"
    }

    # 2. Compile SpaceFighterEditor Win64 Development
    Invoke-Checked -Exe $BuildBat -Arguments @(
        "SpaceFighterEditor", "Win64", "Development",
        "-Project=$ProjectFile", "-WaitMutex", "-FromMsBuild"
    ) -Label "Compile SpaceFighterEditor (Win64 Development)"

    if (-not $SkipImport) {
        # 3. Import all ships into /Game/Generated/Ships and disable Nanite on ship meshes
        $ImportArgs = @("tools\run_unreal.py", "unreal\import_fleet.py")
        if ($UsePublished) {
            $ShipsRoot = Join-Path $RepoRoot "unreal\SpaceFighter\Content\Generated\Ships"
            foreach ($Pattern in ($Factions | ForEach-Object { "${_}_*" })) {
                Get-ChildItem -Path $ShipsRoot -Directory -Filter $Pattern -ErrorAction SilentlyContinue | ForEach-Object {
                    $ShipDir = $_.FullName
                    $MeshName = "SM_" + $_.Name
                    foreach ($Sub in @((Join-Path $ShipDir "$MeshName\Textures"), (Join-Path $ShipDir "$MeshName\Materials"), (Join-Path $ShipDir "SourceLOD"))) {
                        if (Test-Path $Sub) {
                            Remove-Item -Path $Sub -Recurse -Force
                        }
                    }
                }
            }
            $ImportArgs += @("--env", "SF_IMPORT_PUBLISHED=1", "--env", "SF_CLEAN_IMPORT=1")
        }
        $ImportArgs += @("--expect", "Fleet import complete for $ShipCount ships")
        Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + $ImportArgs) -Label "Import $ShipCount vessels into Unreal"

        Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + @(
            "tools\run_unreal.py", "unreal\fix_ship_materials.py",
            "--expect", "Disabled Nanite on $ShipCount ship meshes"
        )) -Label "Disable Nanite on $ShipCount ship meshes"

        if ($UsePublished) {
            $MasterMat = Join-Path $RepoRoot "unreal\SpaceFighter\Content\Materials\M_CapitalHull_Master.uasset"
            if (-not (Test-Path $MasterMat)) {
                Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + @(
                    "tools\run_unreal.py", "unreal\import_textures.py",
                    "--expect", "Imported"
                )) -Label "Import SpaceFighter textures"

                Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + @(
                    "tools\run_unreal.py", "unreal\build_materials.py",
                    "--rhi",
                    "--expect", "Built"
                )) -Label "Build SpaceFighter materials"
            }
            Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + @(
                "tools\run_unreal.py", "unreal\apply_capital_detail.py",
                "--env", "SF_CAPITAL_SHIP=painted",
                "--expect", "Applied shared hull shader to $ShipCount painted ships"
            )) -Label "Apply shared hull shader to $ShipCount painted ships"
        }
    }

    # 4. Verify MissionOne map, materials, and vessel catalog
    Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + @(
        "tools\run_unreal.py", "unreal\verify_mission_one.py",
        "--expect", "vessel catalog verified"
    )) -Label "Verify MissionOne map, materials, and $ShipCount-vessel catalog"

    # 5. Optional standalone Win64 Shipping package
    $PackagedExe = $null
    if ($Package) {
        Invoke-Checked -Exe $RunUatBat -Arguments @(
            "BuildCookRun",
            "-project=$ProjectFile",
            "-noP4",
            "-platform=Win64",
            "-clientconfig=Shipping",
            "-serverconfig=Shipping",
            "-cook", "-allmaps", "-build", "-stage", "-pak", "-archive",
            "-archivedirectory=$ArchiveDir",
            "-utf8output"
        ) -Label "Cook, build, stage, and archive Win64 Shipping"

        $PossibleExes = @(
            (Join-Path $ArchiveDir "SpaceFighter.exe"),
            (Join-Path $ArchiveDir "Windows\SpaceFighter.exe"),
            (Join-Path $ArchiveDir "WindowsNoEditor\SpaceFighter.exe")
        )
        foreach ($cand in $PossibleExes) {
            if (Test-Path $cand) {
                $PackagedExe = $cand
                break
            }
        }
        if ($PackagedExe) {
            $ConfigSrc = Join-Path $RepoRoot "unreal\SpaceFighter\Config\SpaceFighterConfig.ini"
            $ConfigDst = Join-Path (Split-Path -Parent $PackagedExe) "SpaceFighterConfig.ini"
            if (Test-Path $ConfigSrc) {
                Copy-Item -Path $ConfigSrc -Destination $ConfigDst -Force
                Write-Host "Copied editable config next to exe: $ConfigDst" -ForegroundColor Green
            }
            Write-Host "`nPackaged Windows executable: $PackagedExe" -ForegroundColor Green
        } else {
            Write-Warning "BuildCookRun succeeded, check $ArchiveDir for SpaceFighter.exe."
        }
    }

    # 6. Optional dual-suite visual + telemetry self-review
    if ($SelfReview) {
        $CommonReviewArgs = @("tools\self_review.py")
        if ($PackagedExe) {
            $CommonReviewArgs += @("--app", $PackagedExe)
        }
        Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + $CommonReviewArgs + @(
            "--suite", "core", "--tag", "win64_core"
        )) -Label "Self-review suite: core (Missions 1-3)"

        Invoke-Checked -Exe $PyExe -Arguments ($PyArgs + $CommonReviewArgs + @(
            "--suite", "campaign", "--tag", "win64_campaign"
        )) -Label "Self-review suite: campaign (Missions 4-17)"
    }

    Write-Host "`nWindows build complete." -ForegroundColor Green

    if ($OpenEditor -and (Test-Path $EditorExe)) {
        Write-Host "Launching Unreal Editor..." -ForegroundColor Cyan
        Start-Process -FilePath $EditorExe -ArgumentList "`"$ProjectFile`""
    }
} finally {
    Pop-Location
}
