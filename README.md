# Shadcn Widgets · PySide6 绑定与参考示例

用 [uv](https://docs.astral.sh/uv/) 管理的 PySide6 工程。界面上的每一个控件，都是**本项目自己的 C++ 控件库 ShadcnWidgetTools** 通过 shiboken6 绑定驱动的 —— 也就是说，这个工程是「把 ShadcnWidgetTools 转成 PySide6 项目」的参考实现。可复用库在 `src/shadcn/`，参考示例应用单独放在 `example/`，两者不混在同一个包；另有可选的 Qt Widgets Designer 插件工作区包 `designer/`（不进入 `shadcn` wheel，见第 12 节）。上游 C++ 源码位于 `shadcnwidgettools/` Git 子模块。

`example/` 以 C++ 示例 `ShadcnWidgetToolsExample` 为蓝本，用 Python 重写了同一套主窗口、侧栏、面包屑、设置对话框，以及 109 个演示页（含 AI 助手；C++ 另有默认关闭的可选 Lua、Map 页，不在此列）。**原生组件库和 shiboken 绑定已用脚本从上游 v1.8.6 重建并打包；示例页仍以 v1.8.1 为基线**，两者不要混为一谈。

| 首页 | 主题 |
| --- | --- |
| ![overview](docs/screenshots/overview.png) | ![theme](docs/screenshots/theme.png) |

| 按钮 | 输入 |
| --- | --- |
| ![components](docs/screenshots/components.png) | ![forms](docs/screenshots/forms.png) |

| 表格 | 统计数值 |
| --- | --- |
| ![data](docs/screenshots/data.png) | ![statistic](docs/screenshots/statistic.png) |

| 深色模式 · 首页 | 深色模式 · 按钮 |
| --- | --- |
| ![dark overview](docs/screenshots/dark-overview.png) | ![dark components](docs/screenshots/dark-components.png) |

| AI 助手 · 本地模拟回复与图片附件 |
| --- |
| ![AI 助手](docs/screenshots/ai-chat.png) |

## 0. 覆盖范围

| 项 | 值 |
| --- | --- |
| 控件库 / 绑定 | ShadcnWidgetTools **1.8.6**（从上游 `993f9ef` 重新生成、编译并打包，启用单实例库） |
| Python 包版本 | **1.8.6**，与子模块 C++ `project(... VERSION ...)` 一致；侧栏版本也取自包版本 |
| 示例页面基线 | **1.8.1** 的 C++ 示例（109 页） |
| 页面数 | 109（开始 4 + 按钮与操作 9 + 数据录入 26 + 数据展示 38 + 反馈 10 + 浮层与窗口 11 + 导航与布局 11） |
| 与当前 C++ 示例的差异 | v1.8.2–v1.8.5 对 42 个示例页的改动尚未搬到 Python；组件新 API 已随绑定可用。Lua/Map 未移植；其余细节见第 8 节 |
| 发行内容 | `shadcn` wheel 只含可复用库与原生绑定；`example/` 的窗口、页面和译文表**不进入 wheel** |
| 可选 Designer 插件 | 独立工作区包 `shadcn-designer` 1.8.6，向 Qt Widgets Designer 窗口部件盒注册 116 个可预览控件（7 组），另 34 个类明确排除；见 [Designer 插件指南](docs/designer.md) |

「AI 助手」页通过 Qt Network 向所选服务商发出真实请求，支持 OpenAI 兼容格式、Claude 和 DeepSeek 的 SSE 流式回复。三个服务商的地址、模型、推理强度和 Key 分别保存在页面内存中，Key 不会写入磁盘；也可以在启动前分别用 `OPENAI_API_KEY`、`ANTHROPIC_API_KEY`、`DEEPSEEK_API_KEY` 环境变量提供。

## 1. 前置条件

| 项 | 要求 |
| --- | --- |
| 系统 | Windows 10/11 x64（Linux / macOS 见第 9 节） |
| 编译器 | MSVC 2022（Visual Studio 或 Build Tools，需 C++ x64 工具链） |
| Qt SDK | **6.10.1 msvc2022_64**（必须与 PySide6 的 Qt 版本完全一致） |
| Python | 3.12（uv 会按 `.python-version` 自动准备） |
| Git 子模块 | `shadcnwidgettools/`，固定在 v1.8.6（`993f9ef`）；克隆后执行 `git submodule update --init --recursive` |
| 绑定 | `ShadcnWidgetTools.pyd` + `_shadcn_callbacks.pyd`（需自己编译一次，见下节） |

为什么必须自备 Qt SDK：PySide6 的 wheel 里只有 `Qt6*.dll`，没有 `Qt6*.lib`、也没有 moc。要编译 C++ 库和 shiboken 绑定，必须有一份**同版本**的真实 Qt SDK；用 Qt 6.12 编出来的 DLL 会要求 6.12 运行时，和 PySide6 自带的 6.10.1 撞 ABI。

首次取得仓库（递归拉取固定版本的上游子模块）：

```powershell
git clone --recurse-submodules git@github.com:fdklgbh/ShadcnWidgetToolsPySide6.git
cd ShadcnWidgetToolsPySide6
```

已有克隆若缺少子模块，在仓库根目录执行 `git submodule update --init --recursive`。

## 2. 先编译绑定（一次性）

先在仓库根目录执行 `uv sync`（创建/同步 `.venv`，安装 PySide6、绑定生成工具与独立示例包），再编译绑定。脚本自动找 vcvars64 与 Ninja，串起「子模块源码编库 → 装库 → 跑 shiboken → 编 pyd」：

```powershell
pwsh -File bindings/pyside6/build.ps1 -QtDir D:/Qt/6.10.1/msvc2022_64 -PythonExe .venv/Scripts/python.exe
```

应用用到了 150 个可绑定类里的很大一部分（ShadTimeline / ShadSteps / ShadSegmented / ShadDescriptions / ShadDataTable 等）。默认构建扫描安装头目录，收录 150 个带 `SHADCN_EXPORT` 的可绑定类。安装在别处的可选模块统一登记在 [可选绑定清单](bindings/pyside6/optional_bindings.json)（CMake 选项、头目录、静态库和类名）；`build.ps1`、生成器和审计都从这份清单读取，不必逐个修改脚本。本次登记的是单实例库。若要手工指定，完整类表见 `install/pyside610/classes.txt`（151 个类），形式是：

```powershell
pwsh -File bindings/pyside6/build.ps1 ^
  -QtDir D:/Qt/6.10.1/msvc2022_64 ^
  -PythonExe .venv/Scripts/python.exe ^
  -Classes "<完整类表，见 bindings/pyside6/README.md>" ^
  -BindBuildDir build/pyside-binding-all
```

默认产物：`build/pyside-binding/{ShadcnWidgetTools.pyd, _shadcn_callbacks.pyd}`（上面手写 `-BindBuildDir` 的示例则写到指定目录），库安装到 `install/pyside610/`。

通用生成器不翻译 `std::function`，因此构建同时编一个很窄的 C++ 适配扩展 `_shadcn_callbacks.pyd`，`bootstrap.load()` 会自动装上四类 Python 可调用入口：`ShadDataTable.setRowDetailFactory(factory)`、`ShadDatePicker.addPreset(text, resolver)`、`ShadTabView.setDetachHandler(handler)` 和 `ShadToastOptions.onAction`。C++ 组件核心保持上游原样，没有为此修改；如果直接 `import ShadcnWidgetTools` 而不经 `bootstrap.load()`，需自行调用 `shadcn.callbacks.install(Shad)`。

v1.8.5 的重建结果、11 组新 API 与 4 组回调适配回归、接口用法与测试边界，以及示例页未同步的范围，见 [组件绑定重建记录](docs/generated-bindings.md)。

### 2.1 单实例应用（ShadSingleInstance）

上游 1.8.6 的 `ShadSingleInstance` 是可选静态库，原构建默认关闭且不安装。本地 [可选绑定清单](bindings/pyside6/optional_bindings.json) 登记了它的构建选项、头文件目录、静态库与类名：`build.ps1` 据此传 `-DSHADCN_BUILD_SINGLE_INSTANCE=ON`，把编译出的 `ShadcnWidgetToolsSingleInstance.lib` 直接链进主绑定，并从子模块中的 `ShadcnWidgetTools/SingleInstance/ShadSingleInstance.h` 生成声明；不改子模块、不复制实现。主模块构建后可在普通 Python 进程里使用：

```python
import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from shadcn import ShadSingleInstance

app = QApplication(sys.argv)
instance = ShadSingleInstance("my-desktop-app")  # 保持对象存活到进程退出
if not instance.isPrimary():
    instance.sendMessage(b"activate")  # 次实例通知首实例；返回值表示是否送达
    raise SystemExit(0)
window = QMainWindow()
instance.setActivationWindow(window)  # 只引用，不接管窗口所有权
instance.messageReceived.connect(lambda payload: window.show())
window.show()
raise SystemExit(app.exec())
```

消息为 `bytes`/`QByteArray`，单条上限 16 MiB，`sendMessage` 默认最多等待 5 秒。首实例收到消息会恢复、抬升并激活已设置的窗口，再发出 `messageReceived`；典型重跑通过次实例的 `sendMessage(b"")` 唤回首实例。锁和应用内通信按名称、用户与登录会话隔离；同一用户会话触发，跨用户或跨会话不是广播机制。它不是 `QWidget`，因此不进入 Designer 控件盒。行为回归见 `scripts/check_single_instance.py`（真实独立子进程、二进制消息、窗口恢复、释放后重新获锁）。

## 3. 运行

```powershell
uv sync          # 创建/同步 .venv：按 uv.lock 安装库、开发依赖和独立示例包
uv run example   # 启动独立示例应用
uv run shadcn-designer   # 可选：启动带 shadcn 控件的 Qt Widgets Designer
```

仓库根目录的 `example/` 是独立的工作区发行包 `shadcn-example`，有自己的 `example/pyproject.toml`、版本和 `example` 控制台入口（定义在 `example/pyproject.toml`，目标 `example:main`）。它不是 `shadcn` 的子包，也不进 `shadcn` 的 wheel/sdist。`uv sync` 把它作为根工程的 dev 依赖装进开发环境，之后在仓库根目录运行 `uv run example` 即可启动；`uv run python -m example` 仍可用。`shadcn` 库自身没有控制台入口，也不存在 `python -m shadcn`。普通安装 `shadcn` 库不会带上示例；`shadcn` 库运行时只依赖 `pyside6==6.10.1`，`shiboken6-generator` 只在重新生成绑定时才需要。

`uv sync` 不只是首次安装：每次执行都会先确认锁文件，**如果 `pyproject.toml` 的依赖改了，它会重新解析并更新 `uv.lock`**；pyproject 和锁文件都没变时则按已有锁定版本同步，并移除 `.venv` 里未声明的包。它不会仅因为运行一次就主动把所有包升到最新；要主动更新锁定版本用 `uv lock --upgrade`（或 `uv sync --upgrade`）。想保证不改锁文件用 `uv sync --locked`（锁过期就报错）。`pyside6==6.10.1` 是精确版本约束，普通 `uv sync` 也不会越过它。

想把库当普通 Python 包用（`pip install` 一个 wheel，装完不需要仓库、不需要 Qt SDK、不需要环境变量）见**第 11 节**；wheel 不含 `example/`，运行示例仍需这份仓库。

### 直接使用原生控件

原生控件会由包内部按需加载，外部项目不需要手动调用 `load()`。先创建 `QApplication`，再从 `shadcn` 顶层导入：

```python
from PySide6.QtWidgets import QApplication
from shadcn import ShadButton, ShadCard, ShadTheme

app = QApplication([])
card = ShadCard()
button = ShadButton("确定")
theme = ShadTheme.getInstance()
```

首次访问 `Shad*` 原生名称时，包会自动定位并加载 `_native` 中的绑定和 `ShadcnWidgetTools.dll`，同时安装 `std::function` 回调适配。仅导入 `shadcn` 不会加载原生扩展。`shadcn.load()` 和原有回调安装方式仍可使用；需要完整原生模块对象时，可写 `Shad = shadcn.load()`。

## 4. 绑定是怎么被找到的

`src/shadcn/bootstrap.py` 按顺序找同一目录下的两个 pyd（`ShadcnWidgetTools.pyd` 与 `_shadcn_callbacks.pyd`）和 `ShadcnWidgetTools.dll`，找到后用 `os.add_dll_directory` 把 DLL 所在目录加入搜索路径（Python 3.8+ 在 Windows 上不再用 PATH 找扩展模块的依赖，这一步不能省）：

1. pyd 目录（两个 pyd 必须都在）：环境变量 `SHADCN_BINDING_DIR` → `src/shadcn/_native/` → `build/pyside-binding-auto/` → `build/pyside-binding-all/` → `build/pyside-binding/`
2. dll 目录：环境变量 `SHADCN_INSTALL_DIR` → `src/shadcn/_native/` → `install/pyside610/bin` → `install/msvc-release/bin`

第 2 条里的 `_native/` 就是 wheel 装好之后的形态：`site-packages/shadcn/_native/{ShadcnWidgetTools.pyd, _shadcn_callbacks.pyd, ShadcnWidgetTools.dll}`，所以 `pip install` 之后不放任何环境变量也能直接跑（见第 11 节）。源码树里开发时才会回退到仓库的 `build/`、`install/` 目录。

换成别处的绑定：

```powershell
$env:SHADCN_BINDING_DIR = "D:/work/ShadcnBindings"
$env:SHADCN_INSTALL_DIR = "D:/work/ShadcnInstall"
uv run example
```

## 5. 代码结构

```
ShadcnWidgetTools/
├─ pyproject.toml                 # uv 根工程（shadcn 库 + workspace；dev 组另有 shadcn-example、shadcn-designer）
├─ .github/workflows/             # upstream-release.yml：每日检查上游、Windows 编译、回归、附件和 GitHub Release
├─ build_backend.py               # 自带的 PEP 517 后端：只打 shadcn 库与原生绑定（第 11 节）
├─ PORTING.md                     # 从 C++ 移植页面时必须遵守的约定（写页面前先读）
├─ README.md
├─ src/shadcn/                    # 唯一进入发行包的 Python 包：只含可复用库
│  ├─ __init__.py                 # 版本、原生名称懒导出
│  ├─ bootstrap.py                # 加载绑定并安装回调适配（DLL 目录 + 友好报错）
│  ├─ callbacks.py                # 四类 std::function 的 Python 入口与对象保活
│  ├─ flow_layout.py              # ShadFlowLayout 的 Python 等价实现（C++ 那个类无法绑定）
│  └─ navigation.py               # 公共可复用 NavigationInterface（导入路径 shadcn.navigation，见 docs/navigation.md）
├─ example/                       # 独立工作区发行包 shadcn-example，不在 shadcn wheel 中
│  ├─ pyproject.toml              # 自己的元数据与 [project.scripts] example = "example:main"
│  ├─ build_backend.py            # example 的纯 Python 构建后端（editable 入口 / 独立 wheel）
│  ├─ __init__.py / __main__.py   # uv run example 或 python -m example
│  ├─ app.py                      # QApplication / 主窗口 / 截图模式
│  ├─ shell.py                    # MainWindow：ShadWindow + 用户菜单 + 示例页注册，从 shadcn.navigation 导入导航
│  ├─ i18n.py                     # 语言切换：文字查表翻译 + 调 ShadI18n（见第 9 节）
│  ├─ data/translations.json.gz   # 中文源串 → 4 种译文（由 scripts/gen_translations.py 生成）
│  └─ pages/                      # 109 个演示页，仅示例使用
│     ├─ example.py               # ExampleBasePage 骨架 + vbox/hbox/keep 等助手
│     ├─ registry.py              # 109 页的注册表（模块名 → 类名 → 图标 → 分类）
│     ├─ color_swatch.py          # ColorSwatch 自绘控件
│     ├─ muted_item.py            # ExampleMutedItem 占位块
│     ├─ settings_dialog.py       # SettingsDialog
│     ├─ home_page.py / theme_page.py / rtl_page.py / ai_chat_page.py
│     ├─ ai_chat_client.py        # AI 助手的示例层客户端（Qt Network + SSE，非库绑定）
│     └─ actions/ forms/ display/ feedback/ overlays/ navigation/   # 各分类的演示页
├─ bindings/pyside6/              # shiboken6 工程、回调桥接与 Windows 构建脚本 build.ps1
├─ designer/                      # 可选独立工作区发行包 shadcn-designer（不在 shadcn wheel 中）
│  ├─ pyproject.toml              # 自己的 [project.scripts] shadcn-designer = "shadcn_designer:main"
│  ├─ build_backend.py            # 插件自己的纯 Python wheel / editable / sdist 后端
│  └─ shadcn_designer/            # launcher、wrappers（同名原生子类与中文预览）、registry（116 个注册项）和 plugins/
├─ scripts/                       # 生成类表/typesystem/译文、回归检查、版本同步与发布覆盖报告、Designer/示例 onefile 的构建及入口
├─ docs/                          # 绑定重建记录、迁移试验、截图、Designer 指南及真实保存的示例 docs/examples/designer-nested.ui
└─ shadcnwidgettools/             # Git 子模块：上游 C++ 控件库、示例与第三方依赖
```

与 C++ 示例的对应关系（下表 C++ 路径相对于 `shadcnwidgettools/`）：

| C++ 示例 | 这里 |
| --- | --- |
| `MainWindow.cpp` | `example/shell.py` 的 `MainWindow` |
| `ExamplePage/ExampleBasePage.h` | `example/pages/example.py` 的 `ExamplePage`、`add_section` / `add_row` / `add_stretch_item` |
| `ExampleLayout.h`（kFieldWidth 等常量） | `example/pages/example.py` 的 `FIELD_WIDTH` / `WIDE_FIELD_WIDTH` / `FOCUS_RING_WIDTH` |
| `ExampleI18n` + `ShadI18n` | `example/i18n.py`：给文字设置函数打补丁 + 查表翻译，切语言后由 `MainWindow.reload_for_language()` 就地重建窗口内容（见第 9 节） |
| `ShadcnWidgetToolsExample/<分类>/<名字>Page.cpp` | `example/pages/<分类>/<snake>_page.py` |
| `SettingsDialog.cpp` | `example/pages/settings_dialog.py` |
| `ShadFlowLayout` | `src/shadcn/flow_layout.py` 的 `FlowLayout`（可复用库代码） |

需要在自己的窗口里使用侧栏导航时，可直接创建 `shadcn.navigation.NavigationInterface`，用 `add_group` / `add_category` / `add_item` 注册自己的页面，再 `set_home` / `switch_to` 切页。它是普通 `QWidget`，不需要继承示例的 `MainWindow`，也不依赖示例页注册表；完整 API、示例和行为见 [可复用导航指南](docs/navigation.md)。示例主窗口也改用了同一个类，各演示页仍按 `spec.module` 注册为路由。

这里的 `shadcn.navigation` 是 **Python 导入路径**，点号不是目录分隔符：文件是 `src/shadcn/navigation.py`，属于可复用库（会随 `shadcn` wheel 分发）。`example/shell.py` 里写的是 `from shadcn.navigation import NavigationInterface`，只导入这份库实现；示例中并没有第二份导航。外层目录是 `src/` 布局，所以从仓库源码导入时由 editable 安装把 `src/` 加入搜索路径。

## 6. 截图模式（无人值守）

`SHADCN_SHOT` 是**参考示例进程自己的可选环境变量**，只用于自动截图，不是库配置，也不是定位绑定 DLL 的变量（那两个是 `SHADCN_BINDING_DIR` / `SHADCN_INSTALL_DIR`）。不设置它时完全正常交互运行。它仍会打开真实窗口；设置后应用会依次切到指定页面、抓整窗图然后自动退出，用来生成文档截图与回归图：

```powershell
$env:SHADCN_SHOT = "build/shot.png"    # 截图基准路径；实际输出 build/shot-0.png 等
$env:SHADCN_SHOT_PAGES = "0,1,2"       # 页面栈索引，逗号分隔；不设则为 0
uv run example
```

- `$env:NAME = ...` 是 **PowerShell 设置当前终端进程环境变量**的写法（cmd 是 `set NAME=...`，bash 是 `NAME=... command`），不是 README 或 Python 语法。变量的值只是输出路径：`SHADCN_SHOT` 指向 `build/shot.png`、索引为 `0,1,2` 时，会写成 `build/shot-0.png`、`build/shot-1.png`、`build/shot-2.png`（在基础文件名后加 `-索引`）；输出目录会自动创建。
- 只写 `SHADCN_SHOT` 不写 `SHADCN_SHOT_PAGES` 只抓首页（页面栈索引 0）。环境变量的值会被程序读取（`example/app.py`），跑完不会自动清掉；截图后若要在**同一个 PowerShell 窗口**恢复正常启动，先执行 `Remove-Item Env:SHADCN_SHOT` 和 `Remove-Item Env:SHADCN_SHOT_PAGES`（或新开一个终端）。

语言与主题的界面回归（真实 Qt，不访问网络；覆盖五种语言往返、主题模式往返、页面主题回调更新、关闭设置对话框后重新打开）：

```powershell
uv run python scripts/check_language_switching.py
```

导航回归（真实 Qt：普通 `QMainWindow` 中独立使用、输入校验、按钮/面包屑、109 页映射，以及切语言和主题）：

```powershell
uv run python scripts/check_navigation_interface.py
```

版本一致性回归（C++ 子模块 `project VERSION`、`pyproject.toml`、`__version__`、`uv.lock`、已安装元数据与侧栏版本）：

```powershell
uv run python scripts/check_package_version.py
```

顶层原生导出回归（真实 Qt：导入不预载、`from shadcn import ...` 自动加载、控件构造、回调适配、未知名称报错）：

```powershell
uv run python scripts/check_top_level_loading.py
```

发行包边界回归（`shadcn` / `shadcn-example` / `shadcn-designer` 三个包的源码树、元数据与 wheel/sdist 清单：库 wheel 只含 5 个库模块与原生绑定，不含示例、Designer 插件、页面或译文；示例与插件各自独立，插件 wheel 从 zip 实际导入验证）：

```powershell
uv run python scripts/check_package_split.py
```

发布自动化离线回归（临时目录固定样例：同步更新六个文件的八处版本字段且无部分写入；新版本或同版本缺 Release 才编译、Release 查询错误处理；报告对新增未包装类明列缺口，计划遗漏、版本不一致等硬错误阻断发布）：

```powershell
uv run python scripts/check_release_automation.py
```

成员级 API 审计及其离线回归。审计用 libclang 解析真实头文件，并核对 shiboken wrapper 签名/属性表与实际运行时（不是只数同名类）：

```powershell
uv run --with libclang==18.1.1 python scripts/audit_binding_members.py --allow-known-gaps --extra-header-dir shadcnwidgettools/ShadcnWidgetTools/SingleInstance --output build/binding-audit.json --markdown build/binding-audit.md
uv run python scripts/check_binding_member_audit.py
```

`--allow-known-gaps` 只允许已登记并披露的类级/成员缺口；未登记缺口、形参/返回类型错配、属性或信号不一致仍返回非零。省略该参数时，即使只有已登记缺口也会失败。当前本地实跑覆盖 150 个导出类加显式绑定的 `ShadSingleInstance`，共 3346/3346 项公开可调用成员、608/608 个 Q_PROPERTY、216/216 个信号、7/7 个公开字段；`ShadSingleInstance` 不计入导出类分母。唯一整类例外是 `ShadFlowLayout`（15 项，基类 QLayout 无法安全绑定，使用 Python `FlowLayout`）。审计证明签名、元数据与可访问性，不等于每个路径的行为测试；完整范围见 [发布自动化指南](docs/release-automation.md) 第 3.1.1 节。

单实例绑定行为回归（子进程与首实例通信、隐藏窗口恢复、二进制/NUL 消息、释放后重新获锁）；发布工作流也会运行同一脚本：

```powershell
uv run python scripts/check_single_instance.py
```

Designer 插件的无窗口集成回归（真实 Qt/`uic.exe`：116 个包装类与注册接口、所有控件生成 `.ui` 后编译与实例化、StackedWidget/ScrollArea 的运行时子控件、真实 Designer 保存的嵌套示例）：

```powershell
uv run python scripts/check_designer_integration.py
```

单文件 Designer 成品的隔离冒烟（成品不存在时失败；校验 PE x64 GUI、清空宿主 Python 搜索路径后随包 PySide6/原生控件可加载并注册 116 个插件，退出后解包目录已清理）：

```powershell
uv run python scripts/check_designer_onefile.py
```

示例单文件成品的隔离冒烟（校验 PE x64 GUI，在清空宿主 Python/Qt 搜索路径后核对回退后的短侧栏品牌、保留的完整窗口标题及 109 页均可创建/未跳过，再以随包运行时离屏启动并生成 1200×820 整窗截图）：

```powershell
uv run python scripts/check_example_onefile.py
```

## 7. 常见问题

| 现象 | 原因与处理 |
| --- | --- |
| `ImportError: DLL load failed while importing ShadcnWidgetTools` | 找不到 `ShadcnWidgetTools.dll` 或 `shiboken6.abi3.dll`；确认 pyd 与库同版本，并让 `bootstrap.py` 找得到（`SHADCN_BINDING_DIR` / `SHADCN_INSTALL_DIR`） |
| `module ... has no attribute ShadTimeline` | 绑定类表里没包含它，用完整类表重编（见第 2 节） |
| 窗口内容区空白 | `ShadWindow` 必须用 `setCentralWidget(...)`，不能 `setLayout`；控件要保持被 C++ 侧拥有（绑定已用 `<define-ownership owner="c++"/>` 处理，改 typesystem 后必须重跑 configure，只 build 不生效） |
| 属性名找不到 | 绑定保留 C++ 访问器命名：`getThemeMode()` / `setValue()`；PySide6 不把 `Q_PROPERTY` 生成为 Python 同名属性，动态访问用 `obj.property("themeMode")` / `obj.setProperty("...", value)`，不能用 `obj.themeMode` 或 `obj.setThemeMode(...)` 猜描述符 |
| 切页后立刻抓图是空白 | 页面要等一次绘制，延迟 ≥ 700ms 再 `grab()` |
| 加页面后启动就崩 | 多半是 Python 侧新建的布局/控件没留引用，或 FlowLayout 先填控件后挂布局（见 8.6） |
| 自己写的槽收到莫名 `False`（如 `setGeometry(bool)`） | 信号 `clicked(bool)` / `triggered(bool)` 会占掉第一个位置参数；用 `lambda _checked=False: …` 包一层，别让可选参数直接接 `checked` |
| 关掉设置对话框后再切语言报 `Internal C++ object already deleted` | 已修：`example/shell.py` 在取用时用 `shiboken6.isValid()` 判断对话框是否还活着（`WA_DeleteOnClose` 关闭即销毁）；`destroyed` 延迟回调按打开代次清理引用，不再用 `isValid()` 区分「旧对话框刚销毁」和「当前已换新对话框」 |
| 来回切换语言后设置对话框文案和语言下拉对不上（例如旧对话框仍是繁体、下拉已显示简体中文），或切换主题时控制台报水印/头像/签名板的控件 `already deleted` | 已修：旧对话框销毁时不能清掉新对话框的引用；页面监听全局 `themeChanged` 改为连到页面自己的绑定方法，页面随语言重建销毁后连接自动断开。回归：`scripts/check_language_switching.py` |
| 点菜单项/按钮报 `Internal C++ object already deleted` | 容器必须**先挂进卡片**再创建 `addItem/addAction/addButton` 这类 C++ 工厂子对象；回调别捕获 `QAction`（见 8.12） |
| 想换 Python 版本 | pyd 与解释器 ABI 绑定，换解释器必须重跑 `build.ps1` |
| 能不能用 Qt 6.12 | 不能。PySide6 6.10.1 自带 Qt 6.10.1，必须整套 6.10.1 |
| 设置里切语言后文案还是中文 | 译文表覆盖 94% 的中文源串，拼接文案保持中文（见第 9 节）；另外 `i18n.install(Shad)` 必须在建窗口之前调用 |
| 提示框是系统方角白底，不是深色气泡 | 没有安装 `ShadTooltip`。`example/app.py` 的 `_configure_application()` 已按 `main.cpp` 调用 `ShadTooltip.getInstance().install()`；自己嵌 `MainWindow` 时要手动调一次 |
| 关掉程序后进程要卡一下才消失，事件日志里还有 `python.exe` 崩溃、`%LOCALAPPDATA%\CrashDumps` 堆着 `python.exe.*.dmp` | 退出时 PySide6/shiboken 在解释器收尾阶段访问违例（`python312.dll`、`0xC0000005`），Windows 每崩一次就收集一份约 15 MB 转储，所以窗口早已消失、进程迟迟不退。已修：`example/app.py` 的 `run()` 里 `exec()` 返回后 flush + `os._exit(code)`，实测窗口 0.03 s 消失、进程 0.13 s 结束、退出码 0、不再产生转储；自己写入口时别只 `sys.exit(app.exec())`（另见 PORTING.md 第 3 节第 6 条） |
| 关闭时打印 `QDxgiVSyncService not destroyed in time`、`QThreadStorage: entry N destroyed before end of thread` | 都是退出阶段的 Qt 内部提示：前者是图表用 D3D11 渲染时 Qt 的 DXGI VSync 服务没赶在应用收尾前销毁（库侧释放顺序，不影响运行与退出）；后者是 Qt/PySide 线程结束时的线程局部存储提示。`example/app.py` 已默认过滤这两类，其余 Qt 消息照常打印；要看到原文设 `SHADCN_KEEP_QT_NOISE=1` |

## 8. 与 C++ 示例的已知差异

这些差异主要是少量不能自动绑定的 API（例如 QLayout 派生类）和 Python 的对象生命周期特性。`std::function` 参数已由单独的绑定层适配补齐，不走通用生成器：

结构体与 `QFlags` 都已经绑定，不再是差异项：`ShadCandle`、`ShadPasskeyRegistrationOptions/AuthenticationOptions/Credential/Assertion`、`ShadToastOptions`、`ShadTransferItem`（值类型），`ShadWindowType.ButtonFlags`、`ShadDockType.PanelFlags`、`ShadTabViewType.TabFlags`（标志位）。

1. **`std::function` 回调（绑定层适配）**：通用 shiboken 生成仍不会翻译这类参数，但现在 `bootstrap.load()` 会安装 `callbacks.py` 与 `_shadcn_callbacks.pyd`，提供 `ShadDataTable.setRowDetailFactory(factory)`（返回 `QWidget` 或 `None`）、`ShadDatePicker.addPreset(text, resolver)`（零参返回两个 `QDate`）、`ShadTabView.setDetachHandler(handler)`（返回接收标签的 `ShadTabView` 或 `None`）和 `ShadToastOptions.onAction = callback`。传 `None` 可清除前三类（日期预设用 `clearPresets()`）；返回控件由适配层保活到 Qt 销毁，恢复或替换回调会释放旧可调用对象。异常作为 Python unraisable 报告，不跨越 C++ 栈。用法与边界见 [组件绑定重建记录](docs/generated-bindings.md)。

   参考页里通知页仍使用原有的 `ShadToaster.actionTriggered(int)` 信号按 id 分派，标签页的「拆分与合并」仍用固定 `setDragGroup`；这些页面无需依赖旧核心补丁。之前为 `ShadTabView` 试做过的 `tabDetachRequested` / `setDetachTarget` 核心改动已全部撤回，`ShadTabView` 的 C++ 源码回到上游 v1.8.5；新代码应使用 `callbacks` 的公开入口。
2. **ShadIcon 类**：1.8.1 起已绑定（`ShadIcon.fontFamily/font/glyph/pixmap/icon`），可以直接用；字体类 API 必须在 `QApplication` 创建之后调用，否则进程崩溃。水印页与抽屉面板页原先手写的「加载内嵌 `lucide.ttf` + `QPainter` 画字形」已被删掉，改成直接调用 `ShadIcon.pixmap` / `glyph` / `font`（与 C++ 版逐像素一致）。
3. **ShadFlowLayout 无法绑定**：用可复用库 `src/shadcn/flow_layout.py` 的 Python 版 `FlowLayout` 替代。必须**先把容器挂进卡片/窗口，再往里加控件**，顺序反过来会在 `show()` 时反复重入 `heightForWidth` 直接崩溃（RTL 页踩过这个坑）。
4. **ShadListView.emptyState()**：必须在 `ShadListView` 已经挂进 `ShadCard` 之后再取，否则先前拿到的 `ShadEmpty` 包装体会变成 `Internal C++ object already deleted`。
5. **语言切换**：C++ 用 `tr()` + `.qm`，切语言时 `ExampleI18n::bind()` 原地刷新；这里页面里是普通中文字符串，`example/i18n.py` 打补丁在设置文字时查表替换，切语言后就地重建一次窗口内容（窗口不隐藏，页面状态会重置，译文覆盖 94% 的中文源串）。机制与限制见第 9 节。
6. **问卷页**：C++ 用 `shared_ptr` 在多次打开之间累积结果，这里每次打开都新建。
7. **main.cpp 的三件启动配置**：字体（`Segoe UI` + `Microsoft YaHei UI`）、`QLocale::setDefault(中文/中国)`、`shadTooltip->install()`，Python 侧集中在 `example/app.py` 的 `_configure_application()` 里做；不走 `example.app.run()` 而自己建窗口时，这三步要自己补（少了最后一步，所有控件的提示都会退回 Qt 原生方角白底）。
8. **枚举命名**：`ShadIconType.None` 在 Python 里是 `None_`（绕开关键字）。
9. **C++ 工厂方法返回的子对象**（`ShadDropdownMenu.addItem`、`ShadToolbar.addAction`、`ShadInputGroup.addButton` 等）：必须先把**容器**挂进卡片，再调这些方法，否则等容器被挂进卡片时这些子对象的 Python 包装体会变成 `Internal C++ object already deleted`。同理，回调里不要闭包捕获 `QAction`，改捕获 `action.text()` 得到的字符串；`clicked(bool)` 信号会把 `checked` 当成第一个位置参数传进 lambda，写 `lambda name=name: …` 的捕获写法要改成 `lambda _checked=False, name=name: …`。细节见 `PORTING.md` 第 3 节第 5 条。

## 9. 语言切换（i18n）

C++ 示例把界面文字写成 `tr()`，用 `.qm` 翻译，切语言时 `ExampleI18n::bind()` 原地重设文字。Python 版页面里是普通中文字符串，机制换成「查表替换」：

| 步骤 | 位置 |
| --- | --- |
| 从示例的 4 个 `.ts` 抽出「中文源串 → 译文」表，压缩进示例的 `example/data/translations.json.gz`（不进 wheel） | `scripts/gen_translations.py`（改了页面文案后重跑：`uv run python scripts/gen_translations.py`） |
| 给 shiboken 类型和 PySide6 的 `setText` / `setTitle` / `addItem` / `__init__` 等函数打补丁，设置文字时查表替换 | `example/i18n.py` 的 `install()`，由 `example/app.py` 的 `_configure_application()` 调用一次 |
| 切语言：换表，并调用库自带的 `ShadI18n.setLanguage(locale)`（组件库把 `ShadcnWidgetTools_*.qm` 注册在 `:/ShadcnWidgetTools/i18n`，菜单、对话框按钮、日期格式等库内文字随之切换） | `i18n.set_language("en")` |
| 就地重建窗口内容（换掉中央控件，窗口本身不隐藏、不重开），让整棵控件树换语言（C++ 是原地刷新文字，这里重建控件） | `MainWindow.reload_for_language()`，设置对话框的语言下拉已经接好 |

语言列表与 C++ 一致：简体中文 / 繁體中文 / English / 日本語 / 한국어。

已知限制：

- 译文表覆盖页面中文源串的 **94%**（按 `example/pages/` 下非 docstring 的中文字符串常量去重统计为 2476 / 2642）。f-string 拼出来的文案（例如 `"最近点击: %s"`、`"每条消息最多 %s 张图片"`）和移植时新增的说明/报错保持中文；要覆盖它们就在那个位置改用与 `.ts` 一致的源串，或换成 `i18n.tr(...)`。
- 切语言会就地重建窗口内容（约 1 秒，期间窗口保持可见、不闪烁）：当前页面、窗口位置、深浅色、设置对话框的位置都保留，页面里的输入内容和勾选会重置。
- 补丁只作用于「设置文字」的那一刻；运行期再改文字（点击后写状态标签）会自动用当前语言的表，不需要额外处理。

## 10. 其它平台

`bindings/pyside6/build.ps1` 是 Windows 专用的一键脚本；Linux / macOS 直接用 `bindings/pyside6/CMakeLists.txt` 手动两步（详见 `bindings/pyside6/README.md`），把生成的 `.so` / `.dylib` 放进 `src/shadcn/_native/` 即可，库与示例的 Python 代码本身跨平台。

## 11. 打包成 wheel（只分发 shadcn 库）

```powershell
uv build --wheel --out-dir dist/pywheel
# → dist/pywheel/shadcn-1.8.6-cp312-cp312-win_amd64.whl   (约 4.0 MiB)
pip install dist/pywheel/shadcn-1.8.6-cp312-cp312-win_amd64.whl
```

wheel 只含可复用库 `shadcn` 与原生绑定，**不含 `example/` 的窗口、109 个页面或译文表**，也不再提供控制台命令。安装后可以在自己的程序里 `import shadcn` 或使用 `shadcn.navigation`；运行参考示例要在仓库根目录执行 `uv run example`。

Python 包发行版本跟随子模块 `shadcnwidgettools/CMakeLists.txt` 中的 C++ 项目版本号，当前为 **1.8.6**：`pyproject.toml`、`shadcn.__version__`、wheel 元数据、`uv.lock` 和侧栏显示的 `APP_VERSION` 保持一致。升级子模块后用 `uv run python scripts/check_package_version.py` 检查；版本不一致时，wheel 后端也会拒绝打包。

安装后直接导入库即可用：**不需要** `SHADCN_BINDING_DIR` / `SHADCN_INSTALL_DIR`，不需要 Qt SDK，也不需要仓库目录。wheel 里带这些：

| 内容 | 说明 |
| --- | --- |
| `shadcn/**.py` | 5 个库模块：`__init__.py`、`bootstrap.py`、`callbacks.py`、`flow_layout.py`、`navigation.py` |
| `shadcn/_native/ShadcnWidgetTools.pyd` | shiboken 绑定模块（v1.8.6，约 3.9 MiB），内含链接进来的单实例静态库绑定 |
| `shadcn/_native/ShadcnWidgetTools.dll` | C++ 组件库（v1.8.6，约 6.6 MiB） |
| `shadcn/_native/_shadcn_callbacks.pyd` | 四类 `std::function` 的窄 C++ 适配扩展（约 24 KB），由 `bootstrap.load()` 配套安装 |

wheel 标签是 `cp312-cp312-win_amd64`、`Root-Is-Purelib: false`：它含二进制，只对 CPython 3.12 + Windows x64 有效，装到别处 pip 会直接拒绝。Qt 本身不打进去，靠 `Requires-Dist: pyside6==6.10.1` 精确钉版本（绑定是用 6.10.1 的头文件编的，换版本就 ABI 崩）。

后台是 `build_backend.py`（PEP 517，纯标准库、离线可用，不依赖 `uv_build` / `scikit-build-core`）：

- 原生文件来源顺序（主 pyd、DLL、回调扩展三件套必须齐全）：`SHADCN_NATIVE_DIR` → `src/shadcn/_native/` → 仓库 `build/pyside-binding-*/` + `install/pyside610/bin/`；
- 想让它顺便编译：`$env:SHADCN_AUTO_BUILD=1; $env:SHADCN_QT_DIR="D:/Qt/6.10.1/msvc2022_64"`，构建期会调 `bindings/pyside6/build.ps1`；
- `uv build --sdist` 出的是只含库源码、不含二进制和 `example/` 的源码包（装它要本机编，或开 `SHADCN_AUTO_BUILD`）；
- 开发期 `uv run` 走 `build_editable`（一个 `.pth` 指回 `src/`），行为与以前一致。

**目前只出 Windows x64 + CPython 3.12 的轮子。** 其它平台要重打：后端的平台标签已按 `sys.platform` 自动算（macOS 是 `macosx_11_0_<arch>`、Linux 用 `sysconfig.get_platform()` → `manylinux`），但 `NATIVE_FILES` 现在写死三个 Windows 文件（主 `.pyd`、`_shadcn_callbacks.pyd`、`.dll`），Linux/macOS 要在对应平台编译绑定与回调扩展，把后缀及打包清单扩成 `.so` / `.dylib`；顺带还要处理 macOS 的 `@rpath`、Linux 的 Qt 插件与 `libstdc++` 依赖。

## 12. 可选：Qt Widgets Designer 插件

`designer/` 是独立的纯 Python 工作区包 `shadcn-designer`，把 116 个可安全默认构造的真实控件子类注册到 PySide6 自带的 Qt Widgets Designer「窗口部件盒」，按输入与选择、按钮与操作、数据展示等 7 组展示。116 个是**可拖放控件**的数量，不是 150 个绑定类型全部；34 个非 QWidget、抽象类、对话框、浮层或需要宿主的类明确排除，原因在 [Designer 插件指南](docs/designer.md)。

```powershell
uv sync
uv run shadcn-designer                              # 空白 Designer 窗体
uv run shadcn-designer docs/examples/designer-nested.ui   # 真实 Designer 保存的嵌套示例
```

如果系统临时目录不可写，启动器会自动改用可写的应用缓存或源码工作区的 `build/shadcn-designer-temp/`；也可用环境变量 `SHADCN_DESIGNER_TEMP` 显式指定。

包装类保持原生继承并继承真实 `Q_PROPERTY`，构造时提供中文预览（文本、占位提示和少量示例模型）；Designer 保存的 `.ui` 经 `uic` 生成后仍通过同一包装类还原默认预览。动态预览内容不是 Designer 的持久数据模型：需要产品数据时请直接使用 `shadcn` 原生控件或运行时代码显式设置。实测可作为容器的只有 `ShadCard`、`ShadScrollArea`（内容控件 `scrollAreaWidgetContents`）、`ShadResizable`（QSplitter panes）和 `ShadStackedWidget`（预置空白 `page`）；其余复合控件的业务行为用原生 API。插件不随 `shadcn` wheel 安装，生成代码若导入 `shadcn_designer.wrappers`，运行环境也需要这个独立包。

独立构建与验证：

```powershell
uv build --package shadcn-designer --wheel --out-dir dist/pywheel
uv run python scripts/check_designer_integration.py
uv run python scripts/check_package_split.py

# Windows x64 单文件 exe：Nuitka/zstandard 通过 --with 临时安装，不写入项目依赖
uv run --with nuitka==4.4.4 --with zstandard python scripts/build_designer_onefile.py
uv run python scripts/check_designer_onefile.py
```

Nuitka onefile 成品位于 `dist/designer/shadcn-designer.exe`（约 29.9 MiB，Git 忽略）：Nuitka 只编译小型启动器，exe 内嵌的是最小 CPython + Qt Widgets/PySide6/原生绑定便携运行时，不依赖本机 `.venv`、`uv` 或源码目录。构建脚本会先验证便携运行时能导入 116 个控件的注册表；打包细节、临时目录要求与本机实测验收入口见 [Designer 插件指南](docs/designer.md) 第 6.2 节。

真实 Designer GUI 拖放的验收证据、边界及打包清单见 [Designer 插件指南](docs/designer.md)；其中自动化回归覆盖 116 个包装类/注册接口与真实 `uic.exe` 运行时，真实 GUI 的嵌套结果固化为 [designer-nested.ui](docs/examples/designer-nested.ui)。

### 12.1 示例应用的单文件成品

示例参考应用也提供可单独运行的 Windows x64 成品 `dist/example/shadcn-example.exe`（Git 忽略）。侧栏品牌为较短的 `ShadcnWidgetTools`，避免导航栏截断；窗口标题和应用显示名保留完整长名 `ShadcnWidgetToolsPySide6 示例`。库命名空间、上游来源及演示样本里的原项目名不变。

```powershell
uv build --package shadcn --wheel --out-dir dist/pywheel
uv build --package shadcn-example --wheel --out-dir dist/pywheel  # 仅作打包输入的纯 Python wheel
uv run --with nuitka==4.4.4 --with zstandard python scripts/build_example_onefile.py
uv run python scripts/check_example_onefile.py
```

示例 onefile 与 Designer onefile 一样只由 Nuitka 编译轻量启动入口，exe 内是压缩的便携 CPython 3.12 + 最小 Qt Widgets/Network/OpenGL/PySide6/原生绑定 + `example` 包（含翻译词表数据），约 28.4 MiB；不要求系统另装 Python、PySide6 或 `uv`，也不从桌面快捷方式的当前目录读源码。启动器隔离宿主的 `PYTHON*`、虚拟环境、Qt 插件和绑定目录覆盖，再以随包 Python 运行 `-m example`，支持普通窗口启动和原有 `SHADCN_SHOT` 截图参数。打包器把系统安装中的 Qt Network 的 Windows Schannel TLS 后端与网络接口插件一并带入，以便 AI 示例可使用 HTTPS；未带 Qt WebEngine/QML 等无关模块。`shadcn_example-*.whl` 仅用于 staging，不进入发布说明、artifact 或 GitHub Release。

部分自动化工具注入的无写权限 `TEMP` 会让 Nuitka 在入口运行前就解包失败；此时请在调用构建命令的终端中设置一个绝对路径、可写的 `TEMP`/`TMP`。这只是构建机的解包目录要求，普通桌面用户直接双击 exe 即可；成品在正常退出后会清理自己的 onefile 临时目录。

## 13. 每日上游检查、编译、测试与发布

[每日上游发布工作流](.github/workflows/upstream-release.yml) 在每天 UTC 20:00（北京时间次日 04:00）读取子模块上游 `origin main` 的 CMake 版本，也可在 Actions 页面手动触发。**上游版本更高，或当前版本尚未发布 GitHub Release 时，会进入 Windows x64 构建**。同版本且已有 Release 时，上游 main 的新提交只更新子模块 gitlink 并提交推送，不重编已发布版本；无变化或本地版本更高才直接结束。发布前用内置令牌查询 `v<version>` Release：仅 HTTP 404 判为缺失，权限、服务、网络异常会失败而不会误判。新版本构建会同步 gitlink、三套包版本和锁文件，实际编译 C++ 库和 shiboken 绑定，依次运行九组回归（含成员级 API 审计的离线回归），再生成库 wheel、内部验收用 Designer wheel 和便携 onefile。构建产物先过成员级 API 审计，才进入打包和发布。

隔离自检通过后，在新建 venv 中安装本次构建的 wheel，再次验证并运行 `--use-installed-runtime` 成员级审计，最后写出 Release 说明。**上传交接目录有五个文件：库 wheel、`shadcn-designer.exe`、`shadcn-example.exe`、`release-info.md` 和逐项记录核对结果的 `binding-audit.json`。其中 GitHub Release 发布四个下载附件：库 wheel、两个 onefile 与 `binding-audit.json`；`release-info.md` 由 `--notes-file` 写成 Release 正文，不作为附件；`shadcn_designer` 与 `shadcn_example` wheel 仅用于内部验收/打包，不发布。** 报告从**实际安装**的包计算：Wheel 章节列已绑定/未绑定的全部上游导出类，并用成员级证据核对生成签名和 runtime：运行时已绑定的 151 个类（含显式绑定的 `ShadSingleInstance`）内 3346/3346 项公开可调用成员、608/608 个属性、216/216 个信号、7/7 个字段；详情见 [发布自动化指南](docs/release-automation.md) 第 3.1 节。Designer 章节列已进入控件盒的类及分组、未生成的类及原因，区分「明确不注册」与「上游新增已绑定但尚未制作预览包装」，不会把遗漏写成排除，也不会因新包装缺口误拦库发布。计划未绑定成功、成员审计未通过、清单不一致、版本不符或缺少库 wheel/两个 onefile 则拦发布。

决策分支、版本同步与仅更新子模块的提交规则、门禁、首次启用与重跑边界见 [每日上游发布自动化指南](docs/release-automation.md)。build job 只读且仅在所有检查通过后上传交接文件；prepare 只推送同步提交，publish 才创建 Release。若一次运行在构建或发布前失败，且仓库版本已经同步但没有 Release，重新触发工作流会补做编译、测试与发布，无需只依赖失败运行的 Re-run。
