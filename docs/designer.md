# Qt Widgets Designer 插件（shadcn-designer）

可选的独立工作区包 `shadcn-designer` 把 ShadcnWidgetTools 的控件加入 PySide6 自带的 Qt Widgets Designer「窗口部件盒」。插件跟随当前绑定版本 **1.8.6**，要求 **Python ≥ 3.12、PySide6 6.10.1**。它不是 `shadcn` wheel 的一部分，示例应用运行时也不需要它。

## 1. 启动

在仓库根目录先同步工作区，再启动：

```powershell
uv sync
uv run shadcn-designer                         # 新建空白窗体
uv run shadcn-designer path/to/form.ui         # 打开已有的 Designer UI 文件
```

`shadcn-designer` 是 `designer/pyproject.toml` 定义的控制台入口（`shadcn_designer:main`）。启动器调用 PySide6 的 Designer，而不是另起一个仿制的编辑器；它把 `designer/shadcn_designer/plugins/` 放到 `PYSIDE_DESIGNER_PLUGINS` 首位，并传播 `PYTHONPATH`（Windows 另设 `PYTHONHOME=sys.base_prefix`），让独立的 Designer 进程能导入 editable 安装的 `shadcn_designer` 与 `shadcn`。请使用这个入口，不要裸启另一个 Designer 实例后期待它自动发现插件。

启动器还负责给 Designer 子进程准备可写的临时目录。Qt Designer 启动时需要在临时目录创建窗体；若系统 `TEMP`/`TMP` 指向拒绝访问或无效的位置，会出现 `无法在 ... Temp 中创建临时窗体文件：拒绝访问。`。启动器会先实际探测原路径，可用则沿用；不可用则依次尝试应用缓存（Windows 为 `%LOCALAPPDATA%\shadcn-designer\temp`，Linux 为 `$XDG_CACHE_HOME/shadcn-designer/temp` 或 `~/.cache/shadcn-designer/temp`）、源码工作区已忽略的 `build/shadcn-designer-temp/`，最后是当前目录下的 `build/shadcn-designer-temp/`，并把 `TEMP`、`TMP`、`TMPDIR` 统一指到选中的目录。需要自行指定时设置 `SHADCN_DESIGNER_TEMP` 为可写目录；显式指定的目录不可写时启动器会报错退出，不会启动 Qt 后再弹错。

控件在窗口部件盒里的 7 个分组及数量：

| 分组（Designer 中显示为 `Shadcn - …`） | 数量 |
| --- | ---: |
| 输入与选择 | 27 |
| 按钮与操作 | 6 |
| 数据展示 | 36 |
| 反馈与状态 | 8 |
| 导航与菜单 | 12 |
| 布局与容器 | 16 |
| 编辑器与高级视图 | 11 |
| **合计** | **116** |

## 2. 注册方式和包装类

- `designer/shadcn_designer/wrappers.py` 为 116 个可安全默认构造的控件各生成一个**同名动态子类**，例如 `shadcn_designer.wrappers.ShadButton` 是原生 `shadcn.ShadButton` 的子类，保留原生继承链与全部已绑定的 `Q_PROPERTY`。没有复制或重写 C++ 属性。
- `designer/shadcn_designer/registry.py` 的 `register_all()` 先用 `QPyDesignerCustomWidgetCollection.registerCustomWidget(...)` 注册，传入类、模块、分组、提示、容器标志和每个控件的最小 `<ui>` DOM。这里刻意不用老的 `addCustomWidget(Python接口对象)`：在 Windows + PySide6 6.10.1 上后者会原生访问违例；当前写法已经过真实 Designer 验证。
- Designer 使用 Qt 默认图标。上游没有与 Designer 匹配的 qrc 图标，因此不传 `icon`，也不从别的项目借图或伪造资源。
- 插件只在 Designer 的窗口部件盒/预览/`.ui` 生成层工作；运行时的样式、主题、布局与业务行为仍来自 `shadcn` 的原生控件。

### 中文预览和运行时语义

包装类构造时通过公开属性填入少量可编辑的中文预览，例如 `ShadButton.text="按钮"`、`ShadCard.title="卡片"`、输入框 placeholder、`ShadProgress.value=60`。此外 7 个类会填充内部模型：

| 包装类 | 构造时的默认预览内容 |
| --- | --- |
| `ShadComboBox` | 选项一 / 选项二 / 选项三 |
| `ShadTabs` | 概览 / 分析 / 报告 三个标签 |
| `ShadTabView` | 带图标的两页（页面一、页面二）及各自的页面控件 |
| `ShadSegmented` | 概览 / 分析 / 报告 |
| `ShadToggleGroup` | 日 / 周 / 月，选中第一项 |
| `ShadAccordion` | 发货与退货两条问答，第一项展开 |
| `ShadTimeline` | 已提交、已发货两条带时间与说明的记录 |

**预览不是 Designer 的持久数据模型。** 实测中，Designer 保存的 `.ui` 不会把 `ShadComboBox` 的三个条目或 `ShadTabs` 的标签写成 `<item>`/子页；它只保存控件实例、布局几何及用户改写并进入 `.ui` 的属性（例如把按钮 `text` 改成 `Run Demo`）。`.ui` 经 `uic` 生成 `from shadcn_designer.wrappers import …`，运行时同名包装类再次构造，因而得到一份未改写的默认预览，不会叠加成两套。若产品代码不需要预览数据，应直接在 Python 中使用 `from shadcn import ...` 原生控件并自行填充数据；也可以在使用 `setupUi` 后显式覆盖包装对象的标题、选项与模型。不要依靠在 Designer 中临时输入的列表数据在重新打开 `.ui` 后仍保留。

编译后的界面代码依赖 `shadcn_designer.wrappers`，因此运行这种代码的机器不只需要 `shadcn`，还需要安装 `shadcn-designer`。纯原生控件代码不受此约束。

## 3. 容器能力

只有下面四个控件标记为容器（`container=True`）；它们都是原生 Qt 容器控件，Designer 可以把其他控件拖成它们的子级。

| 注册类 | Qt 基类 | Designer 中的结构 |
| --- | --- | --- |
| `ShadCard` | `QWidget` | 拖入的控件成为 Card 的直接子控件，保存为嵌套 `<widget>`。 |
| `ShadScrollArea` | `QScrollArea` | 注册 XML 默认 `widgetResizable=true`，并预置名为 `scrollAreaWidgetContents` 的普通 `QWidget` 内容控件；拖入的控件属于该内容控件。 |
| `ShadResizable` | `QSplitter` | 拖入的控件作为分隔器的 pane（由 QSplitter 管理几何，不写固定 geometry）。 |
| `ShadStackedWidget` | `QStackedWidget` | 注册 XML 预置名为 `page` 的一个空白 `QWidget` 作为第 0 页；没有默认页时 Designer 不接受往里拖控件，有了空页后拖入的控件成为该页子级。 |

上述四种情况都在真实的 Qt Widgets Designer 窗口中用鼠标拖入并保存确认过。例如把 `ShadStackedWidget` 放到窗体、再把 `ShadButton` 拖入其中，得到 `StackedWidget → page(QWidget) → ShadButton` 的真实三级嵌套；样本保存在 [docs/examples/designer-nested.ui](examples/designer-nested.ui)，可直接用 `uv run shadcn-designer docs/examples/designer-nested.ui` 打开。

其他复合控件（如 `ShadAccordion`、`ShadTabs`、`ShadTabView`）仍有可配置的预览，但**未声明为 Designer 容器**；不要期待把任意子控件拖进去会被 Designer 自动接管为业务条目。它们的完整行为仍由运行时原生 API 提供。

## 4. 明确不注册的 34 个类

`registry.EXCLUDED_WIDGETS` 记录每个类的具体原因。它们不是 QWidget，或不能无副作用地独立实例化，因此不放进窗口部件盒。能绑定/导入并不等于适合作为 Designer 可拖放控件。

| 原因类别 | 类 |
| --- | --- |
| 不是 QWidget 的服务/工具/数据对象（10） | `ShadBiometric`、`ShadGraphEdge`、`ShadGraphNode`、`ShadI18n`、`ShadIcon`、`ShadPasskey`、`ShadScreenshot`、`ShadTheme`、`ShadTooltip`、`ShadTour` |
| 不能独立实例化的抽象基类（3） | `ShadCategoryChart`、`ShadChart`、`ShadNotification` |
| 需要文档、宿主、目标控件或持久化运行态（5） | `ShadDockManager`、`ShadDockPanel`、`ShadSidebarLayout`、`ShadToaster`、`ShadWatermark` |
| 模态对话框，应由代码按需打开（5） | `ShadAlertDialog`、`ShadColorDialog`、`ShadCommandDialog`、`ShadDialog`、`ShadInputDialog` |
| 菜单、气泡或浮层，由事件/宿主状态驱动（9） | `ShadBackTop`、`ShadContextMenu`、`ShadDrawer`、`ShadDropdownMenu`、`ShadHoverCard`、`ShadImageViewer`、`ShadLoadingOverlay`、`ShadPopconfirm`、`ShadPopover` |
| 独立应用窗口，不适合嵌入 Designer 页面（2） | `ShadWidget`、`ShadWindow` |

分组数量、名称唯一性、包装类与目录一致、容器标志、XML 可解析等都在注册前由 `_validate_specs()` 校验。

## 5. 回归与验收边界

仓库有两个互补的检查：

```powershell
# 无窗口真实 Qt 回归：包装类、注册接口、uic、运行时嵌套
uv run python scripts/check_designer_integration.py
# 预计 7 / 7 passed。使用 QT_QPA_PLATFORM=offscreen，不会打开 Designer。

# 三个发行包的边界与构建：shadcn / shadcn-example / shadcn-designer
uv run python scripts/check_package_split.py
# 预计 6 / 6 passed。
```

`check_designer_integration.py` 的具体覆盖：

1. 安装元数据与独立控制台入口；116 个唯一类、7 组、34 个互斥排除项。
2. 对每个包装类默认构造，验证原生继承、中文预览属性值、7 组初始化数据；`DESIGNER_WIDGET_NAMES` 是真正可迭代的 tuple。
3. 调用 `register_all()`，通过 Qt 的 `QPyDesignerCustomWidgetCollection.instance().customWidgets()` 逐个核对名称、分组、提示、include file、container 标志和默认 XML。
4. 把 116 条真实注册 XML 合成一个 `.ui`，用 **PySide6 自带的 `uic.exe -g python`** 编译，导出生成的 Python 并在真实 Qt 中 `setupUi()`；校验实例类型、objectName、父级，包括 ScrollArea 内容控件在 viewport 下、StackedWidget 的第 0 页及 `page` 名称。
5. 用 `uic` 编译真实 Designer 保存的 `docs/examples/designer-nested.ui`，核对 StackedWidget 恰好一页、page 是纯 QWidget、ShadButton 的父级是该 page、geometry 和预览文本正确。
6. 用替身函数验证启动器设置环境并把 Designer 的返回值原样传出。

`check_package_split.py` 另外验证 `shadcn` wheel/sdist 不含 designer；`shadcn-designer` 的 wheel 只包含 6 个纯 Python 源文件和元数据，`Requires-Dist` 为 `shadcn` 与 `pyside6==6.10.1`，RECORD 哈希/大小匹配。测试会把生成的 wheel **直接加入 `sys.path` 从 zip 导入**，确认顶层包是 `shadcn_designer/`、可以取得 116 个 spec，避免出现错误的 `shadcn_designer/shadcn_designer/…` 双前缀布局。editable `.pth` 与 sdist 布局也一并检查。

### 真实 GUI 验收（手工）

自动化回归不模拟 Designer 图形界面；以下已在 Windows 桌面用真实 PySide6 Designer 窗口和真实鼠标/键盘输入完成：

- 在过滤后的窗口部件盒拖入 `ShadButton`，编辑 `text=Run Demo`，保存后由 `uic` 加载仍保留用户文本。
- 拖入 `ShadCard` 后再把 `ShadLabel` 拖到卡片内，对象检查器与保存的 XML 均为 `ShadCard → shadLabel(ShadLabel)`。
- `ShadScrollArea` 内拖入 `ShadInput`，后者嵌套进 `scrollAreaWidgetContents`；`ShadResizable` 内拖入 `ShadLabel`，它成为 QSplitter 的 pane。
- 加入 `ShadStackedWidget → page` 后在其内拖入 `ShadButton`；保存、`uic` 编译并实例化后得到一页栈、page 子控件及嵌套按钮。结果固化为上面的示例 `.ui`。
- 拖入 `ShadComboBox` 与 `ShadTabs` 时窗口部件盒预览显示中文内容；保存的 `.ui` 中没有它们的动态项目，重新生成代码后包装构造器只填充一份默认预览。

改动插件后若要做真实 GUI 复验，建议启动新的 Designer 实例（老进程的注册/预览可能仍是旧代码），然后至少重复一张「容器内嵌套 + Ctrl+S + 新实例打开/导出 `uic` 运行」的冒烟流程。

## 6. 独立打包

### 6.1 Python 插件 wheel

```powershell
uv build --package shadcn-designer --wheel --out-dir dist/pywheel
# → dist/pywheel/shadcn_designer-1.8.6-py3-none-any.whl
```

`designer/build_backend.py` 是纯标准库 PEP 517 后端：`build_editable` 放指向 `designer/` 的 `.pth` 和入口；`build_wheel` 是 `py3-none-any` 的纯 Python wheel，保留源码的 `shadcn_designer/` 顶层布局；`build_sdist` 含源码、pyproject 和后端本身。它打包的是**插件**，不会把 5.1 MB 的 `shadcn` 库或原生绑定复制进去；运行时依赖由元数据声明。`uv build --wheel --out-dir dist/pywheel`（不带 `--package`）仍只打根 `shadcn` 库。

### 6.2 Windows x64 单文件 exe（Nuitka onefile）

插件 wheel 需要目标机已有 PySide6 和 `shadcn`；另提供独立的单文件桌面成品。需要先有根库 wheel（`dist/pywheel/shadcn-1.8.6-cp312-cp312-win_amd64.whl`），缺了先构建它；随后在仓库根目录运行：

```powershell
uv build --package shadcn --wheel --out-dir dist/pywheel             # 仅当库 wheel 尚未构建
uv run --with nuitka==4.4.4 --with zstandard python scripts/build_designer_onefile.py
uv run python scripts/check_designer_onefile.py
```

输出 `dist/designer/shadcn-designer.exe`（Windows x64 GUI 子系统；本次最终构建 31,327,232 字节，SHA-256 `529194135c59aef04b83f72ecb2fb8b3e22d562decb2d127936e9bc2172be2f9`）。`dist/`、`build/` 已被 Git 忽略，不属于自动打包进 wheel 的内容。Nuitka 4.4.4 与 zstandard 通过 `uv --with` 临时提供，不写入项目依赖或锁文件。

实现是「小型 Nuitka onefile 启动器 + 内嵌便携运行时」，不是把 Qt/PySide6 全部提前编译成机器码：

- `scripts/designer_onefile_entry.py` 是 Nuitka 编译的入口；`--windows-console-mode=disable`，图标取自 Qt 自带的 `designer.exe`。
- `scripts/build_designer_onefile.py` 先在已忽略的 `build/designer-onefile/runtime/` 暂存最小运行时：CPython 3.12 解释器、标准库和 DLL，PySide6 的 Qt Widgets/Designer 所需 DLL、Python 扩展（含原生绑定间接依赖的 `QtSvg.pyd`）与插件，以及带 `_native/` 的纯 Python `shadcn`、`shadcn_designer` 和三个原生绑定文件。完整 PySide6 约 620 MiB，其中 WebEngine/QML/翻译等无关部分不进入成品；暂存有效载荷为 637 个文件、约 105.7 MiB，压缩后单文件约 29.9 MiB。
- 打包前 `_verify_staged_runtime` 会用**便携解释器本体**导入 116 个控件的注册表并检查原生绑定。Nuitka 使用 `--include-raw-dir`：`--include-data-dir` 会静默跳过 DLL/PYD，不能用于这里。
- 单文件每次启动先解压到自己的临时目录；入口清掉宿主的 `PYTHON*`、`VIRTUAL_ENV`、源码绑定路径与旧 Qt/PySide 插件路径，设好随包 `PYTHONHOME`、`PYTHONPATH`、`PYSIDE_DESIGNER_PLUGINS`，再启动随包 `designer.exe`。退出时清理解压目录；成品不依赖构建机的 `.venv`、`uv` 或源码树。任务管理器强杀进程可能来不及清理该临时目录。
- Nuitka 的解压发生在入口代码运行前，所以原始 `TEMP`/`TMP` 必须可写（普通 Windows 用户的默认临时目录即可）。若终端/沙箱把 `TEMP` 指向不可用位置，请在启动 exe **之前**把 `TEMP`、`TMP` 指到可写目录；`SHADCN_DESIGNER_TEMP` 是入口解压后给 Qt 的覆盖项，不能挽救 Nuitka 的解压失败。

`shadcn-designer.exe --shadcn-self-check` 是无窗口自检开关：入口以隔离环境调用随包 `python.exe`，创建 QCoreApplication、加载携带的原生绑定，校验 `ShadSingleInstance`（含 `isPrimary`、`sendMessage`、`messageReceived`）已编入主模块，再调用 `register_all()` 注册 116 个控件，以退出码返回结果；这个参数不会传给 Designer。`scripts/check_designer_onefile.py` 检查 PE32+ x64 GUI、文件大小，在临时目录中故意设置无效的宿主 Python/venv/Qt/原生绑定路径后运行该自检，并断言退出后解压目录已清理。实测 `2 / 2 passed`。

此前同方案打包成品的真实 GUI 复验（启用单实例库前的打包；启用后的最终成品以隔离自检确认随包 PySide6、ShadSingleInstance 与全部插件注册）：把最终 exe 单独复制到另一个目录，以指向不存在目录的宿主 `VIRTUAL_ENV`/`PYTHONPATH`/`PYTHONHOME` 等环境启动并打开该目录中的空白 `PortableForm`；窗口路径显示运行的 `designer.exe` 来自 exe 自解的 `runtime/site/PySide6`。过滤 `ShadButton` 可见 `Shadcn - 按钮与操作` 分组，拖到窗体后显示「按钮」预览，对象检查器为 `PortableForm → shadButton (ShadButton)`，Ctrl+S 保存出的 `.ui` 含 `ShadButton`、`extends QPushButton`、`header shadcn_designer.wrappers`。该次打包 GUI 拖放验证的是这一个代表控件；116 个构造/属性/uic 自动覆盖见第 5 节，打包后全部 116 个注册由上面的自检覆盖。

## 7. 已知边界

- 目标栈是 Windows x64 + CPython 3.12 + PySide6/Qt 6.10.1（与项目原生绑定一致）；这里只验证了该环境。
- 预览数据来自包装类构造器，不保证成为可跨 Designer 会话持久化的模型；需要真实业务数据的页面用原生控件或运行时显式设置。
- 容器标记限于 `ShadCard`、`ShadScrollArea`、`ShadResizable`、`ShadStackedWidget` 四个；其余控件只作为独立可放置控件提供预览。
- 插件不包含未绑定的 C++ 私有类型、侧栏示例 `MainWindow` 或对话框宿主控制器；34 个排除项已列在第 4 节，不用无预览/不可构造的占位类凑数量。
