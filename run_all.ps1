param (
    [ValidateSet("test", "run", "eval", "serve", "data", "all")]
    [string]$Task = "all",
    [switch]$RealOnly   # leave the synthetic demo records out
)

$ErrorActionPreference = "Stop"

# Ensure a working 64-bit g++ compiler is prioritized in PATH if present
$candidateGccPaths = @(
    "C:\Users\VINOD\scoop\apps\gcc\current\bin",
    "C:\Users\VINOD\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin",
    "C:\Users\VINOD\Downloads\x86_64-15.2.0-release-posix-seh-ucrt-rt_v13-rev0\mingw64\bin"
)
foreach ($gccDir in $candidateGccPaths) {
    if (Test-Path (Join-Path $gccDir "g++.exe")) {
        $env:PATH = "$gccDir;" + $env:PATH
        break
    }
}

function Check-Command {
    param([string]$cmd)
    try {
        $null = Get-Command $cmd -ErrorAction Stop
        return $true
    } catch {
        return $false
    }
}

if (-not (Check-Command "g++")) {
    Write-Host "Error: g++ not found. Please install MSYS2 or MinGW." -ForegroundColor Red
    exit 1
}

$pyCmd = if (Check-Command "python") { "python" } elseif (Check-Command "python3") { "python3" } elseif (Check-Command "py") { "py" } else { "" }
if ($pyCmd -eq "") {
    Write-Host "Error: Python not found." -ForegroundColor Red
    exit 1
}

function Run-Step {
    param([scriptblock]$Code, [string]$Name)
    Write-Host "Running: $Name..." -ForegroundColor Cyan
    try {
        & $Code
        if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne $null) {
            Write-Host "Failed: $Name (Exit code: $LASTEXITCODE)" -ForegroundColor Red
            exit $LASTEXITCODE
        }
    } catch {
        Write-Host "Failed: $Name ($_)" -ForegroundColor Red
        exit 1
    }
}

if ($Task -in @("all", "test", "run")) {
    $shrinkSrc = Get-ChildItem "engine_shrink/src/*.cpp" | Select-Object -ExpandProperty FullName
    $shrinkTests = Get-ChildItem "engine_shrink/tests/*.cpp" | Select-Object -ExpandProperty FullName
    
    $shrinkSrcNoMain = Get-ChildItem "engine_shrink/src/*.cpp" | Where-Object { $_.Name -ne "main.cpp" } | Select-Object -ExpandProperty FullName
    
    Run-Step { g++ -Wall -Wextra -std=c++17 -o engine_shrink/shrink.exe $shrinkSrc } "Compile engine_shrink"
    Run-Step { g++ -Wall -Wextra -std=c++17 -o engine_shrink/run_tests.exe $shrinkSrcNoMain $shrinkTests } "Compile engine_shrink tests"
    Run-Step { g++ -std=c++17 -O2 -Wall -Wextra -o engine_health/health.exe engine_health/src/main.cpp } "Compile engine_health"
    Run-Step { g++ -std=c++17 -O2 -Wall -Wextra -Iengine_health/src -o engine_health/test_health.exe engine_health/tests/test_health.cpp } "Compile engine_health tests"
}

if ($Task -in @("all", "test")) {
    Run-Step { pushd engine_shrink; .\run_tests.exe; popd } "Run engine_shrink tests"
    Run-Step { pushd engine_health; .\test_health.exe; popd } "Run engine_health tests"
}

if ($Task -in @("all", "run", "data")) {
    Run-Step { pushd data; & $pyCmd apply_catalog_fixes.py; & $pyCmd make_synthetic_evidence.py; if ($RealOnly) { & $pyCmd build_history.py --real-only } else { & $pyCmd build_history.py }; popd } "Build price history (evidence.csv + synthetic demo records)"
    Run-Step { & $pyCmd data/validate.py } "Validate data"
}

if ($Task -in @("all", "run")) {
    Run-Step { .\engine_shrink\shrink.exe data out/shrink_results.json } "Run engine_shrink"
    Run-Step { .\engine_health\health.exe data out/health_results.json } "Run engine_health"
    Run-Step { & $pyCmd scripts/publish_web.py } "Publish to web"
}

if ($Task -in @("all", "eval")) {
    Run-Step { & $pyCmd data/evaluate.py } "Run evaluation"
}

if ($Task -in @("all", "serve", "run")) {
    if ($Task -eq "serve") {
        Run-Step { & $pyCmd -m http.server --directory web } "Serve web"
    }
}
