<#
.SYNOPSIS
    Build the ShadcnWidgetTools PySide6 binding (Windows + MSVC 2022 + Ninja).

.DESCRIPTION
    1. compile and install the C++ library with the given Qt SDK;
    2. generate and compile the shiboken6 binding (ShadcnWidgetTools.pyd).
    The Qt SDK version must match the Qt bundled with PySide6.

.EXAMPLE
    pwsh -File bindings\pyside6\build.ps1 -QtDir D:\Qt\6.10.1\msvc2022_64
#>
param(
    [string]$QtDir = $env:SHADCN_QT_DIR,
    [string]$PythonExe = "python",
    [string]$Classes = "auto",
    [string]$InstallDir,
    [string]$LibBuildDir,
    [string]$BindBuildDir,
    [string]$BuildType = "Release"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$cppSource = Join-Path $root "shadcnwidgettools"
if (-not (Test-Path (Join-Path $cppSource "CMakeLists.txt"))) {
    throw "C++ source not found at $cppSource. Run: git submodule update --init --recursive"
}
if (-not $QtDir) {
    throw "-QtDir <Qt SDK msvc2022_64 dir> is required (same Qt version as PySide6)."
}
$QtDir = ($QtDir -replace "\\", "/")
if (-not (Test-Path (Join-Path $QtDir "lib/cmake/Qt6/Qt6Config.cmake"))) {
    throw "Qt6Config.cmake not found under $QtDir"
}
if (-not $InstallDir) { $InstallDir = Join-Path $root "install\pyside610" }
if (-not $LibBuildDir) { $LibBuildDir = Join-Path $root "build\pyside610" }
if (-not $BindBuildDir) { $BindBuildDir = Join-Path $root "build\pyside-binding" }
# Native tools receive these paths as separate arguments; always pass absolute paths.
$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)
$LibBuildDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($LibBuildDir)
$BindBuildDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BindBuildDir)

# ---- 1. locate MSVC toolchain ----
$vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
if (-not (Test-Path $vswhere)) {
    throw "vswhere.exe not found, please install Visual Studio 2022 with C++ tools."
}
$vsPath = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vsPath) { throw "no Visual Studio installation with C++ tools found." }
$vcvars = Join-Path $vsPath "VC\Auxiliary\Build\vcvars64.bat"
$ninjaDir = Join-Path $vsPath "Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja"
if (-not (Test-Path $vcvars)) { throw "vcvars64.bat not found: $vcvars" }

# ---- 2. locate shiboken6 generator ----
$shibokenTools = & $PythonExe -c "import os, shiboken6_generator as s; print(os.path.join(os.path.dirname(s.__file__), 'lib', 'cmake', 'Shiboken6Tools'))"
if (-not (Test-Path $shibokenTools)) {
    throw "Shiboken6Tools not found (install: $PythonExe -m pip install PySide6-Essentials shiboken6-generator)"
}
$shibokenCore = & $PythonExe -c "import os, shiboken6 as s; p = os.path.dirname(os.path.dirname(s.__file__)); print(os.path.join(p, 'shiboken6', 'lib', 'cmake', 'Shiboken6'))"
if (-not (Test-Path $shibokenCore)) {
    throw "Shiboken6 cmake dir not found under $PythonExe"
}
$pyExePath = (Get-Command $PythonExe -ErrorAction SilentlyContinue).Source
if (-not $pyExePath) { $pyExePath = $PythonExe }
$pySideQt = & $PythonExe -c "from PySide6.QtCore import qVersion; print(qVersion())"
$sdkQt = Split-Path (Split-Path $QtDir -Parent) -Leaf
Write-Host "PySide6 Qt: $pySideQt / Qt SDK: $sdkQt ($QtDir)"
if ($pySideQt -ne $sdkQt) {
    Write-Warning "Qt version mismatch: runtime would load the wrong Qt6*.dll. Use the same Qt version as PySide6."
}

# ---- 3. build library + binding ----
# 显式类名列表不依赖安装目录；auto 模式必须在库安装后再扫描生成头文件清单。
$classesFile = Join-Path $InstallDir "classes.txt"
if ($Classes -ne "auto") {
    $classesFlag = "-DSHADCN_PY_CLASSES=" + $Classes
}

$libSteps = @(
    "call ""$vcvars"" >nul",
    "set PATH=$ninjaDir;%PATH%",
    "cmake -S ""$cppSource"" -B ""$LibBuildDir"" -G Ninja -DCMAKE_BUILD_TYPE=$BuildType -DQT_SDK_DIR=$QtDir -DSHADCN_BUILD_EXAMPLE=OFF -DSHADCN_INSTALL=ON -DCMAKE_INSTALL_PREFIX=""$InstallDir""",
    "cmake --build ""$LibBuildDir"" --parallel",
    "cmake --install ""$LibBuildDir"""
)
cmd /c ($libSteps -join " && ")
if ($LASTEXITCODE -ne 0) { throw ("library build failed, cmd exit code " + $LASTEXITCODE) }

# 类名清单：默认扫描刚安装好的头文件，自动收录全部可绑定类（无需手工维护白名单）
if ($Classes -eq "auto") {
    $headerDir = Join-Path $InstallDir "include"
    Write-Host "Scanning installed headers into $classesFile"
    # Pass each option with an attached value; this is unambiguous for both Windows PowerShell and pwsh.
    & $pyExePath (Join-Path $root "scripts\gen_pyside_classlist.py") "--header-dir=$headerDir" "--out=$classesFile"
    if ($LASTEXITCODE -ne 0) { throw "gen_pyside_classlist.py failed" }
    $classesFlag = "-DSHADCN_PY_CLASSES_FILE=" + $classesFile
}

$bindConfigure = @(
    "call ""$vcvars"" >nul",
    "set PATH=$ninjaDir;%PATH%",
    "cmake -S ""$root\bindings\pyside6"" -B ""$BindBuildDir"" -G Ninja -DCMAKE_BUILD_TYPE=$BuildType -DSHADCN_PY_QT_DIR=$QtDir -DSHADCN_PY_INSTALL_DIR=""$InstallDir"" ""$classesFlag"" ""-DShiboken6Tools_DIR=$shibokenTools"" ""-DShiboken6_DIR=$shibokenCore"" ""-DPython_EXECUTABLE=$pyExePath"" ""-DPython3_EXECUTABLE=$pyExePath""",
    "cmake --build ""$BindBuildDir"" --parallel"
)
cmd /c ($bindConfigure -join " && ")
if ($LASTEXITCODE -ne 0) { throw ("binding build failed, cmd exit code " + $LASTEXITCODE) }

$pyd = Join-Path $BindBuildDir "ShadcnWidgetTools.pyd"
Write-Host ""
Write-Host ("binding built: " + $pyd) -ForegroundColor Green
Write-Host "run the demo with:"
Write-Host ('    $env:SHADCN_INSTALL_DIR="' + $InstallDir + '"')
Write-Host ('    $env:SHADCN_BINDING_DIR="' + $BindBuildDir + '"')
Write-Host ('    ' + $PythonExe + ' bindings\pyside6\demo.py')
