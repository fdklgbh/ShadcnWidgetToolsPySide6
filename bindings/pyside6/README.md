# ShadcnWidgetTools · PySide6 绑定

用 **shiboken6**（PySide6 官方的绑定生成器）把 ShadcnWidgetTools 编译成 Python 扩展模块，
在 PySide6 里直接使用 C++ 那套控件：`ShadButton` / `ShadCard` / `ShadBadge` / `ShadLabel` /
`ShadSwitch` / `ShadWindow` / `ShadTheme` …
同一份控件、同一套主题与动画，Python 侧只是多了一层绑定。

| 已验证环境 | 版本 |
| --- | --- |
| 系统 | Windows 10 22H2 x64 |
| 编译器 | MSVC 2022（vcvars64 / Ninja） |
| Qt SDK | 6.10.1 `msvc2022_64` |
| PySide6 | 6.10.1（自带 Qt 6.10.1） |
| Python | 3.12.11 |

![浅色](demo.png)
![深色](demo-dark.png)

## 0. 原理（为什么不能直接用 PySide6 编）

- PySide6 自带一份 Qt（`site-packages/PySide6/Qt6*.dll`），但它的 `lib/` 里**没有 `Qt6*.lib` 导入库**，
  也没有 `moc`。所以绑定编译必须再准备一份**真实的 Qt SDK**（提供 `moc`、`Qt6*.lib`、头文件）。
- 因此流程是三步：**用与 PySide6 同版本的 Qt SDK 编译安装本库 → 用 shiboken6 生成并编译绑定 → Python 导入**。
- **版本必须对齐**：PySide6 6.10.1 就用 Qt 6.10.x 编译，不能用 6.12 编（运行时会加载两份不同版本的
  `Qt6Core.dll`，表现为崩溃或 `undefined symbol`）。

## 1. 一键编译

先把 Python 应用仓库克隆到本地并初始化 `shadcnwidgettools/` C++ 子模块，然后在仓库根目录执行：

```powershell
pwsh -File bindings\pyside6\build.ps1 -QtDir D:\Qt\6.10.1\msvc2022_64 -PythonExe d:\miniforge3\python.exe
```

脚本会自动：用 `vswhere` 找 `vcvars64.bat` 与 Ninja → 按 [可选绑定清单](optional_bindings.json) 开启相应 CMake 选项、编译并安装本库到 `install/pyside610`，同时保留可选静态库输出 → 把清单中的头目录与类名交给生成器，用 `shiboken6_generator` 生成并编译绑定及回调适配扩展，并把对应静态库链入主绑定 → 打印 `build/pyside-binding/ShadcnWidgetTools.pyd` 的位置。

可用参数：

| 参数 | 说明 |
| --- | --- |
| `-QtDir` | Qt SDK 的 `msvc2022_64` 目录（必填，或用环境变量 `SHADCN_QT_DIR`） |
| `-PythonExe` | 装有 PySide6 + shiboken6-generator 的 Python |
| `-Classes` | 要暴露的类。默认 `auto`：扫描安装头文件收录 150 个带导出宏的可绑定类，再纳入清单登记的独立类 `ShadSingleInstance`（共 151 个）。也可传分号分隔的类名走手工白名单；手写名单同样会补入清单登记的类 |
| `-InstallDir` / `-LibBuildDir` / `-BindBuildDir` | 自定义输出目录 |

## 2. 手动编译（等价步骤）

依赖：

```powershell
pip install PySide6==6.10.1 shiboken6-generator==6.10.1
python -m aqt install-qt windows desktop 6.10.1 win64_msvc2022_64 -m qtshadertools -O D:\Qt
```

在 **x64 开发者命令行**（先 `call vcvars64.bat`，Ninja 在 PATH 里）：

```bat
:: 2.1 编译 + 安装本库（Qt 版本 = PySide6 的 Qt 版本）
cmake -S shadcnwidgettools -B build/pyside610 -G Ninja ^
      -DCMAKE_BUILD_TYPE=Release ^
      -DQT_SDK_DIR=D:/Qt/6.10.1/msvc2022_64 ^
      -DSHADCN_BUILD_EXAMPLE=OFF ^
      -DSHADCN_INSTALL=ON ^
      -DCMAKE_INSTALL_PREFIX=%CD%/install/pyside610
cmake --build build/pyside610 --parallel
cmake --install build/pyside610

:: 2.2 生成 + 编译绑定
cmake -S bindings/pyside6 -B build/pyside-binding -G Ninja ^
      -DCMAKE_BUILD_TYPE=Release ^
      -DSHADCN_PY_QT_DIR=D:/Qt/6.10.1/msvc2022_64 ^
      -DSHADCN_PY_INSTALL_DIR=%CD%/install/pyside610 ^
      "-DSHADCN_PY_CLASSES=ShadTheme;ShadWindow;ShadWidget;ShadButton;ShadCard" ^
      "-DShiboken6Tools_DIR=d:/miniforge3/Lib/site-packages/shiboken6_generator/lib/cmake/Shiboken6Tools"
cmake --build build/pyside-binding --parallel
```

产物：

- 库：`install/pyside610/{bin/ShadcnWidgetTools.dll, lib/ShadcnWidgetTools.lib, include/ShadcnWidgetTools/*.h, lib/cmake/ShadcnWidgetTools}`
- 绑定：`build/pyside-binding/ShadcnWidgetTools.pyd`
- 回调适配扩展：`build/pyside-binding/_shadcn_callbacks.pyd`（同一绑定目录，随 CMake 的绑定构建一起编）

`Shiboken6Tools_DIR` 可用一句 Python 算出来：

```powershell
python -c "import os, shiboken6_generator as s; print(os.path.join(os.path.dirname(s.__file__), 'lib', 'cmake', 'Shiboken6Tools'))"
```

### `std::function` 回调适配

`callback_bridge.cpp` 是绑定层的 CPython 扩展，只有五个内部桥接函数；对外的 Python API 在 `src/shadcn/callbacks.py`。它补上四类通用 typesystem 跳过的重载：`ShadDataTable.setRowDetailFactory(factory)`、`ShadDatePicker.addPreset(text, resolver)`、`ShadTabView.setDetachHandler(handler)` 和 `ShadToastOptions.onAction`。原生组件仍用上游的 `std::function` 签名，不需要改组件源码。

用参考应用时，`shadcn.bootstrap.load()` 会导入主绑定并自动调用 `callbacks.install(Shad)`；wheel 同时带三个原生文件。若在别的 Python 工程中直接 `import ShadcnWidgetTools`，请先把绑定目录加入 `sys.path`（同时让 `shadcn` 可导入），再执行下面这段；只导入主绑定不会自动获得回调入口。

```python
import ShadcnWidgetTools as Shad
from shadcn.callbacks import install

install(Shad)
table.setRowDetailFactory(lambda row: row_widget(row))  # QWidget 或 None
picker.addPreset("本周末", lambda: (start_date, end_date))
view.setDetachHandler(lambda source: new_detached_view(source))
options.onAction = lambda: toaster.dismissAll()
```

完整约定、返回值与生命周期、异常处理及测试边界见 [组件绑定重建记录](../../docs/generated-bindings.md)。

## 3. 运行示例

```powershell
python bindings\pyside6\demo.py
```

在仓库根目录运行时，示例会按自身位置定位默认的 `install/pyside610` 与 `build/pyside-binding`；需要切换时再设置上面两个环境变量。

`demo.py` 覆盖：`ShadWindow` 无边框窗口、`ShadCard`、6 种 `ShadButtonType.Variant`、4 种
`ShadBadgeType.Variant`、`ShadKbd`、`ShadInput`、`ShadCheckbox`、`ShadSwitch`（切深浅色）、
`ShadProgress`、`ShadSpinner`、`ShadRating`，以及 `clicked` / `toggled` 信号回 Python 回调。

设置 `SHADCN_DEMO_SHOT=<png 路径>` 可无人值守截图（先浅色、再切深色各抓一张，用于回归对比）。

## 4. 最小可用代码

```python
import os
import sys

import PySide6

INSTALL_DIR = r"...\install\pyside610"      # 本库安装目录
BINDING_DIR = r"...\build\pyside-binding"   # ShadcnWidgetTools.pyd 所在目录

# 关键：让本库 DLL 与 Qt DLL 都能被找到
os.add_dll_directory(os.path.join(INSTALL_DIR, "bin"))
os.add_dll_directory(os.path.dirname(PySide6.__file__))
sys.path.insert(0, BINDING_DIR)

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

import ShadcnWidgetTools as Shad

app = QApplication([])
Shad.ShadTheme.getInstance().setThemeMode(Shad.ShadThemeType.ThemeMode.Light)

win = Shad.ShadWindow()                 # 自带标题栏 / 圆角 / 主题背景
page = QWidget()
lay = QVBoxLayout(page)

btn = Shad.ShadButton("Hello")
btn.setVariant(Shad.ShadButtonType.Variant.Outline)
btn.clicked.connect(lambda: print("clicked"))
lay.addWidget(btn)
lay.addWidget(Shad.ShadBadge("New"))
lay.addWidget(Shad.ShadSwitch())

win.setCentralWidget(page)              # ShadWindow 的内容区只能用 setCentralWidget
win.resize(640, 420)
win.show()
sys.exit(app.exec())
```

## 5. 绑定里到底生成了什么

`scripts/gen_pyside_typesystem.py` 在 CMake 配置期运行，扫描**安装后的头文件**，生成 shiboken 需要的
`global.h` 与 `typesystem_shadcnwidgettools.xml`：

1. 头文件索引：`class SHADCN_EXPORT <类名> : public <基类>` → 类名到头文件的映射；
2. `ShadDef.h` 里所有 `Q_NAMESPACE_EXPORT` 命名空间及其枚举 → `<enum-type>`，
   于是 Python 里可以写 `Shad.ShadButtonType.Variant.Outline`（1.8.5 实测生成 60 个 `namespace-type`、106 个 `enum-type`）；
3. **所有权规则**：形如 `void setXxx(QWidget*)` 的 setter（`setCentralWidget`、`setTitleBarWidget`、
   `setHeaderAction`、`setBuddy`、`setAction`、`setMediaWidget` …），其控件参数由 C++ 侧接管，
   自动生成 `<modify-function><modify-argument index="N"><define-ownership owner="c++"/></modify-argument>`。

第 3 点很关键：不声明 `define-ownership owner="c++"` 时，shiboken 认为 Python 拥有该控件，
`setCentralWidget(page)` 之后一旦局部变量出了作用域，控件就被析构 —— 现象是**内容区一片空白**、
`win.getCentralWidget()` 返回 `None`。加上该规则后，生成的 wrapper 会调用
`Shiboken::Object::releaseOwnership(pyArg)`，控件归 C++ 管，Python 侧不用再刻意保留引用。

v1.8.5 重建实测（`-Classes auto`）：类表的 150 个类全部进入 typesystem——149 个 `object-type` + 8 个 `value-type`，其中 `ShadIcon` 以 `value-type` 暴露（另外 7 个是结构体）。绑定及回调适配扩展成功编译；`scripts/check_generated_bindings.py` 的 11 组新增 API 检查、`scripts/check_callback_adapters.py` 的 4 组回调适配检查全部通过。重建数字、四类 `std::function` 的用法和覆盖边界见 [docs/generated-bindings.md](../../docs/generated-bindings.md)。


`build.ps1 -Classes auto` 默认自动收录全部类；只有要缩小/手工指定白名单时才用 `-DSHADCN_PY_CLASSES`（经 `-Classes` 传入），然后重新 configure、编译绑定。

### 5.1 可选绑定清单

上游 1.8.6 的 `ShadSingleInstance` 位于 `shadcnwidgettools/ShadcnWidgetTools/SingleInstance`，不属于安装头目录，也没有 `SHADCN_EXPORT`。它的启用信息登记在 [optional_bindings.json](optional_bindings.json) 的 `modules` 数组中：`cmake_option` 是传 `=ON` 的开关，`header_dir` 相对子模块源码根，`library` 是构建目录 `lib/` 下的静态库基名（Debug 时追加 `debug_postfix`），`classes` 是要纳入生成、审计和发布统计的类名。`gen_pyside_classlist.load_optional_bindings()` 校验清单；`build.ps1` 读取同一份数据并传给 CMake 的通用列表 `SHADCN_PY_OPTIONAL_HEADER_DIRS` / `SHADCN_PY_OPTIONAL_LIBRARIES`，生成器和成员审计用 `OPTIONAL_CLASSES` / `OPTIONAL_BINDINGS`。

因此新增同类静态库模块时，登记清单即可贯通构建、扫描、绑定链接、覆盖统计和审计，无需逐个改这些脚本。非可空指针的所有权、特殊回调或返回类型策略仍由生成器 / 回调适配层统一处理。该类没有 `QWidget` 基类，Designer 注册表不包含它。Python 用法与回归见根 [README](../../README.md) 第 2.1 节。

## 6. 注意事项

1. **版本一致**：`from PySide6.QtCore import qVersion` 的返回值必须等于编译本库与绑定用的 Qt SDK 版本。
2. **DLL 搜索路径**：不调用 `os.add_dll_directory` 会报
   `ImportError: DLL load failed while importing ShadcnWidgetTools: 找不到指定的模块`。
   分发给别人时，把 `ShadcnWidgetTools.dll` 放到 `.pyd` 同目录即可；需要 `callbacks.install()` 时，把 `_shadcn_callbacks.pyd` 也放在主 `.pyd` 同目录并一起分发。
3. **枚举**：以 `Shad.<枚举命名空间>.<枚举名>.<值>` 访问（如 `Shad.ShadBadgeType.Variant.Destructive`），值就是 int。
4. **getter 名字**：C++ 的 `getXxx()` 在 Python 里保留原名，例如
   `Shad.ShadTheme.getInstance().getThemeMode()`（返回 `0=Light / 1=Dark`），不是 `themeMode`。
5. **内容区挂载**：`ShadWindow` 用 `setCentralWidget(...)`；`ShadWidget` / 普通 `QWidget` 可直接 `setLayout(...)`。
6. **构建产物不入库**：`build/`、`install/`、`dist/` 已在 `.gitignore` 里。

## 7. 常见问题

| 现象 | 原因 / 处理 |
| --- | --- |
| `DLL load failed` | 缺 `os.add_dll_directory`，或 `ShadcnWidgetTools.dll` 不在搜索路径 |
| 窗口出来了但内容区空白 / `getCentralWidget()` 为 `None` | 绑定的所有权规则没生效（旧版 typesystem）。用本文档的生成脚本重新配置 + 编译绑定 |
| 启动即崩溃、`Qt6Core.dll` 版本冲突 | 编译用的 Qt 版本 ≠ PySide6 自带 Qt 版本，换同版本 SDK 重编 |
| 换了 Python 版本后 import 失败 | `.pyd` 与 Python ABI 绑定，换解释器要重新编译绑定（同一份 `ShadcnWidgetTools.dll` 可复用） |
| macOS / Linux | 流程相同（`-DQT_SDK_DIR` 指向对应平台 Qt），本文档以 Windows 为例 |
