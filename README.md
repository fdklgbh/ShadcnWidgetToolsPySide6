# Shadcn Widgets · PySide6 桌面应用

用 [uv](https://docs.astral.sh/uv/) 管理的 PySide6 应用。界面上的每一个控件，都是**本项目自己的 C++ 控件库 ShadcnWidgetTools** 通过 shiboken6 绑定驱动的 —— 也就是说，这个工程是「把 ShadcnWidgetTools 转成 PySide6 项目」的参考实现。仓库根目录是 Python 绑定与应用；上游 C++ 源码位于 `shadcnwidgettools/` Git 子模块。

它以 C++ 示例 `ShadcnWidgetToolsExample` 为蓝本，用 Python 重写了同一套主窗口、侧栏、面包屑、设置对话框，以及 109 个演示页（含 AI 助手；C++ 另有默认关闭的可选 Lua、Map 页，不在此列）。**原生组件库和 shiboken 绑定已用脚本从上游 v1.8.5 重建并打包；示例页仍以 v1.8.1 为基线**，两者不要混为一谈。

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
| 控件库 / 绑定 | ShadcnWidgetTools **1.8.5**（从上游 `59845fa` 重新生成、编译并打包） |
| 示例页面基线 | **1.8.1** 的 C++ 示例（109 页） |
| 页面数 | 109（开始 4 + 按钮与操作 9 + 数据录入 26 + 数据展示 38 + 反馈 10 + 浮层与窗口 11 + 导航与布局 11） |
| 与当前 C++ 示例的差异 | v1.8.2–v1.8.5 对 42 个示例页的改动尚未搬到 Python；组件新 API 已随绑定可用。Lua/Map 未移植；其余细节见第 8 节 |

「AI 助手」页通过 Qt Network 向所选服务商发出真实请求，支持 OpenAI 兼容格式、Claude 和 DeepSeek 的 SSE 流式回复。三个服务商的地址、模型、推理强度和 Key 分别保存在页面内存中，Key 不会写入磁盘；也可以在启动前分别用 `OPENAI_API_KEY`、`ANTHROPIC_API_KEY`、`DEEPSEEK_API_KEY` 环境变量提供。

## 1. 前置条件

| 项 | 要求 |
| --- | --- |
| 系统 | Windows 10/11 x64（Linux / macOS 见第 9 节） |
| 编译器 | MSVC 2022（Visual Studio 或 Build Tools，需 C++ x64 工具链） |
| Qt SDK | **6.10.1 msvc2022_64**（必须与 PySide6 的 Qt 版本完全一致） |
| Python | 3.12（uv 会按 `.python-version` 自动准备） |
| Git 子模块 | `shadcnwidgettools/`，固定在 v1.8.5（`59845fa`）；克隆后执行 `git submodule update --init --recursive` |
| 绑定 | `ShadcnWidgetTools.pyd` + `_shadcn_callbacks.pyd`（需自己编译一次，见下节） |

为什么必须自备 Qt SDK：PySide6 的 wheel 里只有 `Qt6*.dll`，没有 `Qt6*.lib`、也没有 moc。要编译 C++ 库和 shiboken 绑定，必须有一份**同版本**的真实 Qt SDK；用 Qt 6.12 编出来的 DLL 会要求 6.12 运行时，和 PySide6 自带的 6.10.1 撞 ABI。

首次取得仓库（递归拉取固定版本的上游子模块）：

```powershell
git clone --recurse-submodules git@github.com:fdklgbh/ShadcnWidgetToolsPySide6.git
cd ShadcnWidgetToolsPySide6
```

已有克隆若缺少子模块，在仓库根目录执行 `git submodule update --init --recursive`。

## 2. 先编译绑定（一次性）

先在仓库根目录执行 `uv sync`（创建 `.venv`，安装 PySide6 和绑定生成工具），再编译绑定。脚本自动找 vcvars64 与 Ninja，串起「子模块源码编库 → 装库 → 跑 shiboken → 编 pyd」：

```powershell
pwsh -File bindings/pyside6/build.ps1 -QtDir D:/Qt/6.10.1/msvc2022_64 -PythonExe .venv/Scripts/python.exe
```

应用用到了 150 个可绑定类里的很大一部分（ShadTimeline / ShadSteps / ShadSegmented / ShadDescriptions / ShadDataTable 等）。`build.ps1` 现在默认自动扫描头文件、收录全部 150 个类；若要手工指定，完整类表见 `install/pyside610/classes.txt`，形式是：

```powershell
pwsh -File bindings/pyside6/build.ps1 ^
  -QtDir D:/Qt/6.10.1/msvc2022_64 ^
  -PythonExe .venv/Scripts/python.exe ^
  -Classes "<完整类表，见 bindings/pyside6/README.md>" ^
  -BindBuildDir build/pyside-binding-all
```

默认产物：`build/pyside-binding/{ShadcnWidgetTools.pyd, _shadcn_callbacks.pyd}`（上面手写 `-BindBuildDir` 的示例则写到指定目录），库安装到 `install/pyside610/`。

通用生成器不翻译 `std::function`，因此构建同时编一个很窄的 C++ 适配扩展 `_shadcn_callbacks.pyd`，`bootstrap.load()` 会自动装上四类 Python 可调用入口：`ShadDataTable.setRowDetailFactory(factory)`、`ShadDatePicker.addPreset(text, resolver)`、`ShadTabView.setDetachHandler(handler)` 和 `ShadToastOptions.onAction`。C++ 组件核心保持上游 v1.8.5 原样，没有为此修改；如果直接 `import ShadcnWidgetTools` 而不经 `bootstrap.load()`，需自行调用 `shadcn_pyside.callbacks.install(Shad)`。

v1.8.5 的重建结果、11 组新 API 与 4 组回调适配回归、接口用法与测试边界，以及示例页未同步的范围，见 [组件绑定重建记录](docs/generated-bindings.md)。

## 3. 运行

```powershell
uv sync          # 创建 .venv 并安装 pyside6==6.10.1
uv run shadcn-pyside
# 等价于：uv run python -m shadcn_pyside
```

uv 工程运行时只依赖 `pyside6==6.10.1`；`shiboken6-generator` 在 dev 依赖组里，只在重新生成绑定时才需要。

想把它当普通 Python 包用（`pip install` 一个 wheel，装完不需要仓库、不需要 Qt SDK、不需要环境变量）见**第 11 节**。

## 4. 绑定是怎么被找到的

`src/shadcn_pyside/bootstrap.py` 按顺序找同一目录下的两个 pyd（`ShadcnWidgetTools.pyd` 与 `_shadcn_callbacks.pyd`）和 `ShadcnWidgetTools.dll`，找到后用 `os.add_dll_directory` 把 DLL 所在目录加入搜索路径（Python 3.8+ 在 Windows 上不再用 PATH 找扩展模块的依赖，这一步不能省）：

1. pyd 目录（两个 pyd 必须都在）：环境变量 `SHADCN_BINDING_DIR` → `src/shadcn_pyside/_native/` → `build/pyside-binding-auto/` → `build/pyside-binding-all/` → `build/pyside-binding/`
2. dll 目录：环境变量 `SHADCN_INSTALL_DIR` → `src/shadcn_pyside/_native/` → `install/pyside610/bin` → `install/msvc-release/bin`

第 2 条里的 `_native/` 就是 wheel 装好之后的形态：`site-packages/shadcn_pyside/_native/{ShadcnWidgetTools.pyd, _shadcn_callbacks.pyd, ShadcnWidgetTools.dll}`，所以 `pip install` 之后不放任何环境变量也能直接跑（见第 11 节）。源码树里开发时才会回退到仓库的 `build/`、`install/` 目录。

换成别处的绑定：

```powershell
$env:SHADCN_BINDING_DIR = "D:/work/ShadcnBindings"
$env:SHADCN_INSTALL_DIR = "D:/work/ShadcnInstall"
uv run shadcn-pyside
```

## 5. 代码结构

```
ShadcnWidgetTools/
├─ pyproject.toml                 # uv 工程（pyside6==6.10.1；dev 组：shiboken6-generator）
├─ build_backend.py               # 自带的 PEP 517 后端：打内含原生绑定的平台 wheel（第 11 节）
├─ PORTING.md                     # 从 C++ 移植页面时必须遵守的约定（写页面前先读）
├─ README.md
├─ src/shadcn_pyside/
│  ├─ bootstrap.py                # 加载绑定并安装回调适配（DLL 目录 + 友好报错）
│  ├─ callbacks.py                # 四类 std::function 的 Python 入口与对象保活
│  ├─ app.py                      # QApplication / 主窗口 / 截图模式
│  ├─ shell.py                    # MainWindow：ShadWindow + 侧栏 + 面包屑 + 用户菜单 + 页面栈
│  ├─ flow_layout.py              # ShadFlowLayout 的 Python 等价实现（C++ 那个类无法绑定）
│  ├─ i18n.py                     # 语言切换：文字查表翻译 + 调 ShadI18n（见第 9 节）
│  ├─ data/translations.json.gz   # 中文源串 → 4 种译文（由 scripts/gen_translations.py 生成）
│  └─ pages/
│     ├─ example.py               # ExampleBasePage 骨架 + vbox/hbox/keep 等助手
│     ├─ registry.py              # 109 页的注册表（模块名 → 类名 → 图标 → 分类）
│     ├─ color_swatch.py          # ColorSwatch 自绘控件
│     ├─ muted_item.py            # ExampleMutedItem 占位块
│     ├─ settings_dialog.py       # SettingsDialog
│     ├─ home_page.py / theme_page.py / rtl_page.py / ai_chat_page.py
│     ├─ ai_chat_client.py         # AI 助手的示例层客户端（Qt Network + SSE，非库绑定）
│     └─ actions/ forms/ display/ feedback/ overlays/ navigation/   # 各分类的演示页
├─ bindings/pyside6/              # shiboken6 工程、回调桥接与 Windows 构建脚本 build.ps1
├─ scripts/                       # 生成类表/typesystem/译文、回归检查与迁移试验
├─ docs/                          # 绑定重建记录、迁移试验、截图
└─ shadcnwidgettools/             # Git 子模块：上游 C++ 控件库、示例与第三方依赖
```

与 C++ 示例的对应关系（下表 C++ 路径相对于 `shadcnwidgettools/`）：

| C++ 示例 | 这里 |
| --- | --- |
| `MainWindow.cpp` | `shell.py` 的 `MainWindow` |
| `ExamplePage/ExampleBasePage.h` | `pages/example.py` 的 `ExamplePage`、`add_section` / `add_row` / `add_stretch_item` |
| `ExampleLayout.h`（kFieldWidth 等常量） | `pages/example.py` 的 `FIELD_WIDTH` / `WIDE_FIELD_WIDTH` / `FOCUS_RING_WIDTH` |
| `ExampleI18n` + `ShadI18n` | `i18n.py`：给文字设置函数打补丁 + 查表翻译，切语言后由 `MainWindow.reload_for_language()` 就地重建窗口内容（见第 9 节） |
| `ShadcnWidgetToolsExample/<分类>/<名字>Page.cpp` | `pages/<分类>/<snake>_page.py` |
| `SettingsDialog.cpp` | `pages/settings_dialog.py` |
| `ShadFlowLayout` | `flow_layout.py` 的 `FlowLayout` |

## 6. 截图模式（无人值守）

设置 `SHADCN_SHOT` 后应用会自己切页、抓整窗图、退出，用来做文档与回归：

```powershell
$env:SHADCN_SHOT = "F:/tmp/shot.png"   # 输出 <stem>-<页面序号>.png
$env:SHADCN_SHOT_PAGES = "0,1,2"       # 要抓的页面栈索引（默认 0）
uv run shadcn-pyside
```

语言与主题的界面回归（真实 Qt，不访问网络；覆盖五种语言往返、主题模式往返、页面主题回调更新、关闭设置对话框后重新打开）：

```powershell
uv run python scripts/check_language_switching.py
```

## 7. 常见问题

| 现象 | 原因与处理 |
| --- | --- |
| `ImportError: DLL load failed while importing ShadcnWidgetTools` | 找不到 `ShadcnWidgetTools.dll` 或 `shiboken6.abi3.dll`；确认 pyd 与库同版本，并让 `bootstrap.py` 找得到（`SHADCN_BINDING_DIR` / `SHADCN_INSTALL_DIR`） |
| `module ... has no attribute ShadTimeline` | 绑定类表里没包含它，用完整类表重编（见第 2 节） |
| 窗口内容区空白 | `ShadWindow` 必须用 `setCentralWidget(...)`，不能 `setLayout`；控件要保持被 C++ 侧拥有（绑定已用 `<define-ownership owner="c++"/>` 处理，改 typesystem 后必须重跑 configure，只 build 不生效） |
| 属性名找不到 | 绑定保留 C++ 命名：`getThemeMode()` / `setValue()`，不是 `themeMode` |
| 切页后立刻抓图是空白 | 页面要等一次绘制，延迟 ≥ 700ms 再 `grab()` |
| 加页面后启动就崩 | 多半是 Python 侧新建的布局/控件没留引用，或 FlowLayout 先填控件后挂布局（见 8.6） |
| 自己写的槽收到莫名 `False`（如 `setGeometry(bool)`） | 信号 `clicked(bool)` / `triggered(bool)` 会占掉第一个位置参数；用 `lambda _checked=False: …` 包一层，别让可选参数直接接 `checked` |
| 关掉设置对话框后再切语言报 `Internal C++ object already deleted` | 已修：`shell.py` 在取用时用 `shiboken6.isValid()` 判断对话框是否还活着（`WA_DeleteOnClose` 关闭即销毁）；`destroyed` 延迟回调按打开代次清理引用，不再用 `isValid()` 区分「旧对话框刚销毁」和「当前已换新对话框」 |
| 来回切换语言后设置对话框文案和语言下拉对不上（例如旧对话框仍是繁体、下拉已显示简体中文），或切换主题时控制台报水印/头像/签名板的控件 `already deleted` | 已修：旧对话框销毁时不能清掉新对话框的引用；页面监听全局 `themeChanged` 改为连到页面自己的绑定方法，页面随语言重建销毁后连接自动断开。回归：`scripts/check_language_switching.py` |
| 点菜单项/按钮报 `Internal C++ object already deleted` | 容器必须**先挂进卡片**再创建 `addItem/addAction/addButton` 这类 C++ 工厂子对象；回调别捕获 `QAction`（见 8.12） |
| 想换 Python 版本 | pyd 与解释器 ABI 绑定，换解释器必须重跑 `build.ps1` |
| 能不能用 Qt 6.12 | 不能。PySide6 6.10.1 自带 Qt 6.10.1，必须整套 6.10.1 |
| 设置里切语言后文案还是中文 | 译文表覆盖 94% 的中文源串，拼接文案保持中文（见第 9 节）；另外 `i18n.install(Shad)` 必须在建窗口之前调用 |
| 提示框是系统方角白底，不是深色气泡 | 没有安装 `ShadTooltip`。`app.py` 的 `_configure_application()` 已按 `main.cpp` 调用 `ShadTooltip.getInstance().install()`；自己嵌 `MainWindow` 时要手动调一次 |
| 关掉程序后进程要卡一下才消失，事件日志里还有 `python.exe` 崩溃、`%LOCALAPPDATA%\CrashDumps` 堆着 `python.exe.*.dmp` | 退出时 PySide6/shiboken 在解释器收尾阶段访问违例（`python312.dll`、`0xC0000005`），Windows 每崩一次就收集一份约 15 MB 转储，所以窗口早已消失、进程迟迟不退。已修：`app.py` 的 `run()` 里 `exec()` 返回后 flush + `os._exit(code)`，实测窗口 0.03 s 消失、进程 0.13 s 结束、退出码 0、不再产生转储；自己写入口时别只 `sys.exit(app.exec())`（另见 PORTING.md 第 3 节第 6 条） |
| 关闭时打印 `QDxgiVSyncService not destroyed in time`、`QThreadStorage: entry N destroyed before end of thread` | 都是退出阶段的 Qt 内部提示：前者是图表用 D3D11 渲染时 Qt 的 DXGI VSync 服务没赶在应用收尾前销毁（库侧释放顺序，不影响运行与退出）；后者是 Qt/PySide 线程结束时的线程局部存储提示。`app.py` 已默认过滤这两类，其余 Qt 消息照常打印；要看到原文设 `SHADCN_KEEP_QT_NOISE=1` |

## 8. 与 C++ 示例的已知差异

这些差异主要是少量不能自动绑定的 API（例如 QLayout 派生类）和 Python 的对象生命周期特性。`std::function` 参数已由单独的绑定层适配补齐，不走通用生成器：

结构体与 `QFlags` 都已经绑定，不再是差异项：`ShadCandle`、`ShadPasskeyRegistrationOptions/AuthenticationOptions/Credential/Assertion`、`ShadToastOptions`、`ShadTransferItem`（值类型），`ShadWindowType.ButtonFlags`、`ShadDockType.PanelFlags`、`ShadTabViewType.TabFlags`（标志位）。

1. **`std::function` 回调（绑定层适配）**：通用 shiboken 生成仍不会翻译这类参数，但现在 `bootstrap.load()` 会安装 `callbacks.py` 与 `_shadcn_callbacks.pyd`，提供 `ShadDataTable.setRowDetailFactory(factory)`（返回 `QWidget` 或 `None`）、`ShadDatePicker.addPreset(text, resolver)`（零参返回两个 `QDate`）、`ShadTabView.setDetachHandler(handler)`（返回接收标签的 `ShadTabView` 或 `None`）和 `ShadToastOptions.onAction = callback`。传 `None` 可清除前三类（日期预设用 `clearPresets()`）；返回控件由适配层保活到 Qt 销毁，恢复或替换回调会释放旧可调用对象。异常作为 Python unraisable 报告，不跨越 C++ 栈。用法与边界见 [组件绑定重建记录](docs/generated-bindings.md)。

   参考页里通知页仍使用原有的 `ShadToaster.actionTriggered(int)` 信号按 id 分派，标签页的「拆分与合并」仍用固定 `setDragGroup`；这些页面无需依赖旧核心补丁。之前为 `ShadTabView` 试做过的 `tabDetachRequested` / `setDetachTarget` 核心改动已全部撤回，`ShadTabView` 的 C++ 源码回到上游 v1.8.5；新代码应使用 `callbacks` 的公开入口。
2. **ShadIcon 类**：1.8.1 起已绑定（`ShadIcon.fontFamily/font/glyph/pixmap/icon`），可以直接用；字体类 API 必须在 `QApplication` 创建之后调用，否则进程崩溃。水印页与抽屉面板页原先手写的「加载内嵌 `lucide.ttf` + `QPainter` 画字形」已被删掉，改成直接调用 `ShadIcon.pixmap` / `glyph` / `font`（与 C++ 版逐像素一致）。
3. **ShadFlowLayout 无法绑定**：用 `flow_layout.py` 的 Python 版 `FlowLayout` 替代。必须**先把容器挂进卡片/窗口，再往里加控件**，顺序反过来会在 `show()` 时反复重入 `heightForWidth` 直接崩溃（RTL 页踩过这个坑）。
4. **ShadListView.emptyState()**：必须在 `ShadListView` 已经挂进 `ShadCard` 之后再取，否则先前拿到的 `ShadEmpty` 包装体会变成 `Internal C++ object already deleted`。
5. **语言切换**：C++ 用 `tr()` + `.qm`，切语言时 `ExampleI18n::bind()` 原地刷新；这里页面里是普通中文字符串，`i18n.py` 打补丁在设置文字时查表替换，切语言后就地重建一次窗口内容（窗口不隐藏，页面状态会重置，译文覆盖 94% 的中文源串）。机制与限制见第 9 节。
6. **问卷页**：C++ 用 `shared_ptr` 在多次打开之间累积结果，这里每次打开都新建。
7. **main.cpp 的三件启动配置**：字体（`Segoe UI` + `Microsoft YaHei UI`）、`QLocale::setDefault(中文/中国)`、`shadTooltip->install()`，Python 侧集中在 `app.py` 的 `_configure_application()` 里做；不走 `app.run()` 而自己建窗口时，这三步要自己补（少了最后一步，所有控件的提示都会退回 Qt 原生方角白底）。
8. **枚举命名**：`ShadIconType.None` 在 Python 里是 `None_`（绕开关键字）。
9. **C++ 工厂方法返回的子对象**（`ShadDropdownMenu.addItem`、`ShadToolbar.addAction`、`ShadInputGroup.addButton` 等）：必须先把**容器**挂进卡片，再调这些方法，否则等容器被挂进卡片时这些子对象的 Python 包装体会变成 `Internal C++ object already deleted`。同理，回调里不要闭包捕获 `QAction`，改捕获 `action.text()` 得到的字符串；`clicked(bool)` 信号会把 `checked` 当成第一个位置参数传进 lambda，写 `lambda name=name: …` 的捕获写法要改成 `lambda _checked=False, name=name: …`。细节见 `PORTING.md` 第 3 节第 5 条。

## 9. 语言切换（i18n）

C++ 示例把界面文字写成 `tr()`，用 `.qm` 翻译，切语言时 `ExampleI18n::bind()` 原地重设文字。Python 版页面里是普通中文字符串，机制换成「查表替换」：

| 步骤 | 位置 |
| --- | --- |
| 从示例的 4 个 `.ts` 抽出「中文源串 → 译文」表，压缩进包内 `data/translations.json.gz` | `scripts/gen_translations.py`（改了页面文案后重跑：`uv run python scripts/gen_translations.py`） |
| 给 shiboken 类型和 PySide6 的 `setText` / `setTitle` / `addItem` / `__init__` 等函数打补丁，设置文字时查表替换 | `i18n.py` 的 `install()`，由 `app.py` 的 `_configure_application()` 调用一次 |
| 切语言：换表，并调用库自带的 `ShadI18n.setLanguage(locale)`（组件库把 `ShadcnWidgetTools_*.qm` 注册在 `:/ShadcnWidgetTools/i18n`，菜单、对话框按钮、日期格式等库内文字随之切换） | `i18n.set_language("en")` |
| 就地重建窗口内容（换掉中央控件，窗口本身不隐藏、不重开），让整棵控件树换语言（C++ 是原地刷新文字，这里重建控件） | `MainWindow.reload_for_language()`，设置对话框的语言下拉已经接好 |

语言列表与 C++ 一致：简体中文 / 繁體中文 / English / 日本語 / 한국어。

已知限制：

- 译文表覆盖页面中文源串的 **94%**（按 `pages/` 下非 docstring 的中文字符串常量去重统计为 2476 / 2642）。f-string 拼出来的文案（例如 `"最近点击: %s"`、`"每条消息最多 %s 张图片"`）和移植时新增的说明/报错保持中文；要覆盖它们就在那个位置改用与 `.ts` 一致的源串，或换成 `i18n.tr(...)`。
- 切语言会就地重建窗口内容（约 1 秒，期间窗口保持可见、不闪烁）：当前页面、窗口位置、深浅色、设置对话框的位置都保留，页面里的输入内容和勾选会重置。
- 补丁只作用于「设置文字」的那一刻；运行期再改文字（点击后写状态标签）会自动用当前语言的表，不需要额外处理。

## 10. 其它平台

`bindings/pyside6/build.ps1` 是 Windows 专用的一键脚本；Linux / macOS 直接用 `bindings/pyside6/CMakeLists.txt` 手动两步（详见 `bindings/pyside6/README.md`），把生成的 `.so` / `.dylib` 放进 `src/shadcn_pyside/_native/` 即可，应用代码本身跨平台。

## 11. 打包成 wheel（`pip install` 即用）

```powershell
uv build --wheel --out-dir dist/pywheel
# → dist/pywheel/shadcn_pyside-0.1.0-cp312-cp312-win_amd64.whl   (约 5.7 MB)
pip install dist/pywheel/shadcn_pyside-0.1.0-cp312-cp312-win_amd64.whl
shadcn-pyside          # 或 python -m shadcn_pyside
```

装完就能跑：**不需要** `SHADCN_BINDING_DIR` / `SHADCN_INSTALL_DIR`，不需要 Qt SDK，也不需要仓库目录。wheel 里带这些：

| 内容 | 说明 |
| --- | --- |
| `shadcn_pyside/**.py` | 130 个模块、109 个页面（含 `callbacks.py`） |
| `shadcn_pyside/data/translations.json.gz` | 译文表 |
| `shadcn_pyside/_native/ShadcnWidgetTools.pyd` | shiboken 绑定模块（v1.8.5，约 7.7 MB） |
| `shadcn_pyside/_native/ShadcnWidgetTools.dll` | C++ 组件库（v1.8.5，约 6.9 MB） |
| `shadcn_pyside/_native/_shadcn_callbacks.pyd` | 四类 `std::function` 的窄 C++ 适配扩展（约 24 KB），由 `bootstrap.load()` 配套安装 |
| `entry_points.txt` | console script `shadcn-pyside` |

wheel 标签是 `cp312-cp312-win_amd64`、`Root-Is-Purelib: false`：它含二进制，只对 CPython 3.12 + Windows x64 有效，装到别处 pip 会直接拒绝。Qt 本身不打进去，靠 `Requires-Dist: pyside6==6.10.1` 精确钉版本（绑定是用 6.10.1 的头文件编的，换版本就 ABI 崩）。

后台是 `build_backend.py`（PEP 517，纯标准库、离线可用，不依赖 `uv_build` / `scikit-build-core`）：

- 原生文件来源顺序（主 pyd、DLL、回调扩展三件套必须齐全）：`SHADCN_NATIVE_DIR` → `src/shadcn_pyside/_native/` → 仓库 `build/pyside-binding-*/` + `install/pyside610/bin/`；
- 想让它顺便编译：`$env:SHADCN_AUTO_BUILD=1; $env:SHADCN_QT_DIR="D:/Qt/6.10.1/msvc2022_64"`，构建期会调 `bindings/pyside6/build.ps1`；
- `uv build --sdist` 出的是不含二进制的源码包（装它要本机编，或开 `SHADCN_AUTO_BUILD`）；
- 开发期 `uv run` 走 `build_editable`（一个 `.pth` 指回 `src/`），行为与以前一致。

**目前只出 Windows x64 + CPython 3.12 的轮子。** 其它平台要重打：后端的平台标签已按 `sys.platform` 自动算（macOS 是 `macosx_11_0_<arch>`、Linux 用 `sysconfig.get_platform()` → `manylinux`），但 `NATIVE_FILES` 现在写死三个 Windows 文件（主 `.pyd`、`_shadcn_callbacks.pyd`、`.dll`），Linux/macOS 要在对应平台编译绑定与回调扩展，把后缀及打包清单扩成 `.so` / `.dylib`；顺带还要处理 macOS 的 `@rpath`、Linux 的 Qt 插件与 `libstdc++` 依赖。
