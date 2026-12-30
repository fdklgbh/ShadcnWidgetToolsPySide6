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

# ---- optional bindings: one manifest drives build + generators + audits ----
# 头文件不在 core 安装树里的可选静态库从这里读取。新增可选模块只登记 JSON；
# 不在本脚本或绑定源码里追加某个类的专用开关、目录变量或链接代码。
$optionalManifest = Get-Content -LiteralPath (Join-Path $root "bindings\pyside6\optional_bindings.json") -Raw -Encoding UTF8 | ConvertFrom-Json
if ($optionalManifest.schema -ne 1) { throw "optional_bindings.json: unsupported schema" }
$optionalCMakeFlags = @()
$optionalHeaderDirs = @()
$optionalLibraries = @()
foreach ($optionalModule in @($optionalManifest.modules)) {
    if ($optionalModule.cmake_option -notmatch "^[A-Za-z0-9_]+$" -or $optionalModule.library -notmatch "^[A-Za-z0-9_.-]+$" -or -not $optionalModule.header_dir) {
        throw "optional_bindings.json: invalid optional module entry"
    }
    $optionalCMakeFlags += ("-D" + $optionalModule.cmake_option + "=ON")
    $optionalHeaderDir = Join-Path $cppSource $optionalModule.header_dir
    if (-not (Test-Path -LiteralPath $optionalHeaderDir -PathType Container)) { throw "optional binding header directory not found: $optionalHeaderDir" }
    $optionalHeaderDirs += $optionalHeaderDir
    $debugPostfix = if ($BuildType -eq "Debug") { [string]$optionalModule.debug_postfix } else { "" }
    $optionalLibraries += Join-Path $LibBuildDir ("lib\" + $optionalModule.library + $debugPostfix + ".lib")
}
$optionalCMakeFlagsText = $optionalCMakeFlags -join " "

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

# 在 .cmd 文件中加载 MSVC 环境并调用 CMake。不能用 pwsh7 的 `cmd /c` 拼接整条带引号的命令行：
# 参数重新转义后可能在 GitHub runner 上丢失 vcvars 环境，使 CMake 选中 MinGW 编译器去链接 MSVC Qt。
# 显式指定 cl.exe；编译器不在 vcvars 环境中时，cmake 配置阶段就失败，不会等到链接才失败。
New-Item -ItemType Directory -Force -Path $LibBuildDir | Out-Null
$libBatch = Join-Path $LibBuildDir "run-shadcn-library-build.cmd"
$libBatchText = @'
@echo off
call "__VCVARS__" >nul
if errorlevel 1 exit /b %errorlevel%
set "PATH=__NINJA__;%PATH%"
cmake -S "__SOURCE__" -B "__LIB_BUILD__" -G Ninja -DCMAKE_BUILD_TYPE=__BUILD_TYPE__ -DCMAKE_C_COMPILER=cl.exe -DCMAKE_CXX_COMPILER=cl.exe -DQT_SDK_DIR="__QT_DIR__" -DSHADCN_BUILD_EXAMPLE=OFF -DSHADCN_INSTALL=ON __OPTIONAL_CMAKE_FLAGS__ -DCMAKE_INSTALL_PREFIX="__INSTALL__"
if errorlevel 1 exit /b %errorlevel%
cmake --build "__LIB_BUILD__" --parallel
if errorlevel 1 exit /b %errorlevel%
cmake --install "__LIB_BUILD__"
exit /b %errorlevel%
'@
$libBatchText = $libBatchText.Replace("__VCVARS__", $vcvars).Replace("__NINJA__", $ninjaDir).Replace("__SOURCE__", $cppSource).Replace("__LIB_BUILD__", $LibBuildDir).Replace("__BUILD_TYPE__", $BuildType).Replace("__QT_DIR__", $QtDir).Replace("__INSTALL__", $InstallDir).Replace("__OPTIONAL_CMAKE_FLAGS__", $optionalCMakeFlagsText)
Set-Content -LiteralPath $libBatch -Value $libBatchText -Encoding Ascii
& $libBatch
if ($LASTEXITCODE -ne 0) { throw ("library build failed, cmd exit code " + $LASTEXITCODE) }

# 类名清单：默认扫描刚安装好的头文件，自动收录全部可绑定类（无需手工维护白名单）
if ($Classes -eq "auto") {
    $headerDir = Join-Path $InstallDir "include"
    Write-Host "Scanning installed headers into $classesFile"
    # Pass each option with an attached value; this is unambiguous for both Windows PowerShell and pwsh.
    $classListArgs = @("--header-dir", $headerDir) + $optionalHeaderDirs + @("--out=$classesFile")
    & $pyExePath (Join-Path $root "scripts\gen_pyside_classlist.py") @classListArgs
    if ($LASTEXITCODE -ne 0) { throw "gen_pyside_classlist.py failed" }
    $classesFlag = "-DSHADCN_PY_CLASSES_FILE=" + $classesFile
}

New-Item -ItemType Directory -Force -Path $BindBuildDir | Out-Null
# 可选静态库既不随 core 安装，也没有导出宏。把清单列出的已编译库和
# 公开头文件目录成对交给 shiboken；绑定源码无需知道具体是哪个可选模块。
foreach ($optionalLibrary in $optionalLibraries) {
    if (-not (Test-Path -LiteralPath $optionalLibrary -PathType Leaf)) { throw "optional binding static library not found: $optionalLibrary" }
}

$bindingBatch = Join-Path $BindBuildDir "run-shadcn-binding-build.cmd"
$bindingBatchText = @'
@echo off
call "__VCVARS__" >nul
if errorlevel 1 exit /b %errorlevel%
set "PATH=__NINJA__;%PATH%"
cmake -S "__BIND_SOURCE__" -B "__BIND_BUILD__" -G Ninja -DCMAKE_BUILD_TYPE=__BUILD_TYPE__ -DCMAKE_C_COMPILER=cl.exe -DCMAKE_CXX_COMPILER=cl.exe -DSHADCN_PY_QT_DIR="__QT_DIR__" -DSHADCN_PY_INSTALL_DIR="__INSTALL__" __CLASSES_FLAG__ "-DSHADCN_PY_OPTIONAL_HEADER_DIRS=__OPTIONAL_HEADER_DIRS__" "-DSHADCN_PY_OPTIONAL_LIBRARIES=__OPTIONAL_LIBRARIES__" "-DShiboken6Tools_DIR=__SHIBOKEN_TOOLS__" "-DShiboken6_DIR=__SHIBOKEN_CORE__" "-DPython_EXECUTABLE=__PYTHON_EXE__" "-DPython3_EXECUTABLE=__PYTHON_EXE__"
if errorlevel 1 exit /b %errorlevel%
cmake --build "__BIND_BUILD__" --parallel
if errorlevel 1 exit /b %errorlevel%
exit /b %errorlevel%
'@
$bindingBatchText = $bindingBatchText.Replace("__VCVARS__", $vcvars).Replace("__NINJA__", $ninjaDir).Replace("__BIND_SOURCE__", (Join-Path $root "bindings\pyside6")).Replace("__BIND_BUILD__", $BindBuildDir).Replace("__BUILD_TYPE__", $BuildType).Replace("__QT_DIR__", $QtDir).Replace("__INSTALL__", $InstallDir).Replace("__CLASSES_FLAG__", $classesFlag).Replace("__OPTIONAL_HEADER_DIRS__", ($optionalHeaderDirs -join ";")).Replace("__OPTIONAL_LIBRARIES__", ($optionalLibraries -join ";")).Replace("__SHIBOKEN_TOOLS__", $shibokenTools).Replace("__SHIBOKEN_CORE__", $shibokenCore).Replace("__PYTHON_EXE__", $pyExePath)
Set-Content -LiteralPath $bindingBatch -Value $bindingBatchText -Encoding Ascii
& $bindingBatch
if ($LASTEXITCODE -ne 0) { throw ("binding build failed, cmd exit code " + $LASTEXITCODE) }

$pyd = Join-Path $BindBuildDir "ShadcnWidgetTools.pyd"
Write-Host ""
Write-Host ("binding built: " + $pyd) -ForegroundColor Green
Write-Host "run the demo with:"
Write-Host ('    $env:SHADCN_INSTALL_DIR="' + $InstallDir + '"')
Write-Host ('    $env:SHADCN_BINDING_DIR="' + $BindBuildDir + '"')
Write-Host ('    ' + $PythonExe + ' bindings\pyside6\demo.py')
