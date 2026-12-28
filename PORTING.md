# C++ 示例移植约定（PySide6）

目标：把 `shadcnwidgettools/ShadcnWidgetToolsExample/ExamplePage/*Page.cpp` 逐页 1:1 移植成 Python，
控件、文字、层级、间距、图标都要与 C++ 版一致。
示例应用与可复用的 `shadcn` 库分开放：以下页面、UI 辅助和语言层都在仓库根目录的 `example/` 中，不进入 wheel。

## 1. 文件与命名

- 页面放在 `example/pages/<分组>/<模块>.py`，分组目录：
  `actions`（按钮与操作）、`forms`（数据录入）、`display`（数据展示）、
  `feedback`（反馈）、`overlays`（浮层与窗口）、`navigation`（导航与布局）。
- 一个 C++ 页面文件对应一个 Python 模块，类名沿用 C++（`BadgePage`、`CardPage`…），
  构造签名 `def __init__(self, parent=None)`。
- 每个分组目录下需要 `__init__.py`（可为空）。

## 2. 页面骨架

```python
from shadcn.bootstrap import load
from example.pages.example import ExamplePage, FIELD_WIDTH, vbox, hbox, add_layout, keep

Shad = load()


class BadgePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("徽章", "ShadBadge：用于展示状态或计数的徽章。", parent)
        card = self.add_section("变体", "默认、次要、危险与描边四种变体")
        self.add_row(card, [Shad.ShadBadge("徽章", Shad.ShadBadgeType.Default), ...])
```

`ExamplePage` 已按 `ExampleBasePage.cpp` 复刻：滚动区内容 32/28/32/32 边距、16 间距、
标题 30px Bold、说明 16px MutedForeground。

API：

| 方法 | 对应 C++ |
| --- | --- |
| `add_section(title, desc)` | `addSection` → 返回 `ShadCard` |
| `add_row(card, [widget, ...])` | `addRow`（ShadFlowLayout，自动换行） |
| `add_item(card, widget)` | `addItem`（左对齐追加） |
| `add_stretch_item(card, widget)` | `addStretchItem`（整宽追加） |
| `add_description_widget(widget)` | `addDescriptionWidget` |
| `card.contentLayout()` | 卡片内容区布局（已 spacing 12） |
| `vbox/hbox(items, spacing=, margins=)` | `new QVBoxLayout/new QHBoxLayout` |
| `add_layout(parent_layout, layout)` | `parentLayout->addLayout(...)` |
| `grid_widget(columns=2, spacing=12)` | `createGridLayout` |
| `add_to_grid(layout, widget, columns=2)` | `addToGrid` |
| `FIELD_WIDTH` / `WIDE_FIELD_WIDTH` / `FOCUS_RING_WIDTH` | `ExampleLayout` 常量 |

常量 `Shad` 是绑定模块，类名与枚举都是 `Shad.` 前缀。

## 3. 必须遵守的六条硬规则

1. **文字直接写死**。C++ 的 `ExampleI18n::bind(...)` 只用于切换语言，Python 版忽略，
   把 `tr("…")` 里的中文按原顺序 `setText` 上去（按钮/标签/卡片标题/说明都要）。
2. **Python 里新建的 QLayout 必须留引用**。`layout.addLayout(x)` /
   `card.contentLayout().addLayout(x)` 之后一定调 `add_layout()`（或直接用 `vbox/hbox`，
   它们会自动保活）。否则包装器被回收 → C++ 对象销毁 → 访问冲突崩溃。
3. **流式排列只用 `add_row`**。`ShadFlowLayout` 没有绑定；`add_row` 内部用
   `shadcn.flow_layout.FlowLayout`。不要自己 `FlowLayout()` 后先加控件再挂布局，
   顺序必须是「先 `card.contentLayout().addLayout(row)`，再 `row.addWidget(...)`」
   （`add_row` 已经处理）。

4. **对象所有权**。`setCentralWidget` / `setTitleBarWidget` / `setHeaderAction` 等接口在绑定里
   已标成 `<define-ownership owner="c++"/>`，把 Python 控件交给 C++ 后不要再去改它的父对象。
   反过来，**先取子控件包装体、再把父控件挂进卡片**的顺序也可能失效
   （例如 `ShadListView.emptyState()` 必须在 `ShadListView` 挂进 `ShadCard` 之后再取，
   否则抛 `RuntimeError: Internal C++ object already deleted`）。

5. **先挂进卡片，再创建 C++ 工厂返回的子对象**（最容易踩的一条）。
   `ShadDropdownMenu.addItem/addMenu/addCheckableItem/addRadioItem`、
   `ShadToolbar.addAction/addMenu/addRadioItem`、`ShadInputGroup.addButton`、
   `ShadButtonGroup` 内部创建等，这些方法返回的包装体只要是在**容器还没挂进 ShadCard 内容区**
   时创建的，等容器被 `card.contentLayout().addWidget(...)` 挂进去的那一刻就会变成
   “already deleted”（C++ 对象其实还活着，只是包装体被判失效，重新 findChildren 拿到的是好包装体）。

   ```python
   card = self.add_section("基础用法", "…")
   toolbar = Shad.ShadToolbar()           # 空容器
   self.add_stretch_item(card, toolbar)   # ① 先挂进卡片
   action = toolbar.addAction("加粗")      # ② 再创建 C++ 工厂子对象
   action.triggered.connect(...)           # ③ 之后随便用都有效
   ```

   推论：**读 `.text()` 这类属性也必须在挂载前做完**。回调里不要闭包捕获 `QAction`／
   `QPushButton`，改捕获字符串（`text = action.text()` 之后 `lambda t=text: ...`），
   或者用 `itemTriggered(QAction*)` 这种信号形参（信号自带新的有效包装体）。
   已验证无效的做法：`setParent` 到卡片内容控件再挂、`show()` 之后再挂、换宿主控件类型、
   把引用 keep 住——都不管用；唯一可靠的是「先挂容器，再建子对象」。

6. **连 C++ 独占对象的信号时不要用匿名 lambda**。`ShadTheme.getInstance()`、
   `ShadI18n.getInstance()`、`ShadToaster.forWindow(…)` 这些对象由 C++ 创建，
   把**只被连接持有**的匿名 lambda 交给它们的信号（例如
   `theme.baseColorChanged.connect(lambda v: group.setCurrentIndex(int(v)))`），
   PySide6 在解释器收尾销毁这类临时可调用对象时会访问违例
   （故障模块 `python312.dll`，`0xC0000005`）。症状：关掉窗口后进程崩溃，
   Windows 每次都收集一份约 15 MB 转储到 `%LOCALAPPDATA%\CrashDumps`，
   用户感觉「关程序要卡一会」。改成有名字的函数/绑定方法并保住引用：

   ```python
   def on_base_color_changed(color, group=group):
       group.setCurrentIndex(int(color))

   self._on_base_color_changed = on_base_color_changed   # 保住引用
   theme.baseColorChanged.connect(on_base_color_changed)
   ```

   页面里监听长期存在的单例信号（典型是 `themeChanged`）时，应连到**页面自己的绑定方法**
   （`theme.themeChanged.connect(self._update_image)`），而不是局部闭包。绑定方法以页面这个
   `QObject` 为接收者，页面随语言切换重建销毁时 Qt 会自动断开；闭包会被单例一直持有，
   之后切主题仍会执行并访问已删除的 `QLabel` / `ShadWatermark` / `ShadAvatar`，控制台满屏
   `Internal C++ object already deleted`。

   `example/app.py` 另有兜底：`exec()` 返回后 `sys.stdout.flush()` + `os._exit(code)`，
   跳过解释器收尾，退出码干净且不会拉出转储。

## 4. 常用绑定速查

- 枚举：`Shad.ShadButtonType.Variant.Outline`、`Shad.ShadButtonType.Size.IconSmall`、
  `Shad.ShadBadgeType.Variant.Destructive`、`Shad.ShadItemType.Variant.Outline`、
  `Shad.ShadThemeType.MutedForeground`、`Shad.ShadSidebarType.Collapsible.Icon`。
  很多枚举有扁平写法：`Shad.ShadBadgeType.Outline` 等价于 `...Variant.Outline`。
- 图标：C++ 的 `ShadIcon::House` → `Shad.ShadIconType.House`。
  （`ShadIcon` 类在 1.8.1 已绑定，提供 `fontFamily/font/glyph/pixmap/icon`；多数场合仍只需枚举。字体类 API 必须在 `QApplication` 创建之后调用。）徽章/按钮用 `setShadIcon(...)`，
  `ShadItem.setMediaIcon(...)`，`ShadButton(icon, ...)` 之类按 C++ 源码里的方法名照抄。
- 主题色：`label.setColorRole(Shad.ShadThemeType.MutedForeground)`。
- 尺寸：`Shad.ShadButtonType.Size.IconSmall`。
- **连接槽函数**：把 C++ 对象（尤其是 `ShadTheme.getInstance()`、`ShadToaster.forWindow()` 这类
  单例/工厂对象）的**成员函数**直接连到信号上，PySide 会尝试把它注入对象的动态元对象并打印
  `addMetaMethod: Cannot add dynamic method "setFollowSystemTheme(bool)" … : No Wrapper found`
  （连接本身有效，只是噪音）。统一用 lambda 包一层：
  `switch.toggled.connect(lambda checked: theme.setFollowSystemTheme(checked))`、
  `button.clicked.connect(lambda: toaster.dismissAll())`。
- **`clicked(bool)` 会占用第一个位置参数**：`def on_click(btn=some_button)` 这样写，真实点击时
  `btn` 收到的是 `False`。一律写成 `def on_click(_checked=False, btn=some_button)`。
  `QAction.triggered(bool)` 同理：连到带可选参数的槽（如 `def _open_settings(geometry=None)`）时，
  `geometry` 会收到 `False`。用 `action.triggered.connect(lambda _checked=False: self._open_settings())`。
- **`WA_DeleteOnClose` 的对话框引用会悬空**：存下来的对话框被关掉后，Python 变量指向的是已删除的
  C++ 对象，碰任何方法都抛 `RuntimeError: Internal C++ object already deleted`。取值前用
  `shiboken6.isValid(obj)` 检查（见 `example/shell.py` 的 `_live_settings_dialog()`），并接 `destroyed` 清引用。
  注意 `ShadDialog` 有关闭动画，`destroyed` 异步到达且槽内包装体可能仍报告 `isValid()`；若关闭后
  会立刻重建并保存新对话框，回调必须用打开代次（`_settings_dialog_generation`）判断自己是否为
  当前所有者，不能无条件清空 `self._settings_dialog`，也不能仅靠对象有效性判断。
- **界面文字与语言**：`example/i18n.py` 给 `setText` / `setTitle` / `addItem` / `__init__` 这类
  函数打了补丁，设置文字时按「中文源串 → 译文」表替换。写新页面照旧写中文即可，不要自己写
  `tr()`；f-string 拼出来的文案不会被翻译，需要时用与 `.ts` 一致的整条源串。
- 全部可用类：`import shadcn.bootstrap` 后 `dir(Shad)` 可列出全部已绑定名字（含 `*Type` 枚举）。
  已确认**没有**绑定：`ShadFlowLayout`、`ShadMap*`、`ShadLua`。`ShadIcon` 已在 1.8.1 绑定；C++ 和 Python 示例里都不存在 `ShadAiChat` 类（AI 页使用普通库控件，客户端是示例层的 `AiChatClient`）。

## 5. 自检（每个页面都必须做）

用 `tools.win_bash`（Git Bash 风格路径，不是 PowerShell），命令写成一行用 `&&` / `;` 串联。

- **整页截图**：`SHADCN_SHOT=shots/x.png SHADCN_SHOT_PAGES=<页面栈索引>` 后运行
  `.venv/Scripts/python.exe -m example`，会抓 `shots/x-<索引>.png`（1200x820 整窗）。
- **单页多页批量**：自己写一个临时脚本，把页面塞进 `ShadWindow` 的 `ShadScrollArea` 后
  `setCurrentIndex` 切页，**每页至少等 700ms 再 `grab()`**（200ms 会抓到空白图），
  `page.widget().grab()` 拿整页高度。窗口用 `hide()` 保留引用，`close()` 会让进程中途退出。

出图后**与 C++ 源码逐项比对**：区块数量与标题、控件数量与文字、图标、颜色变体、是否有残留空白。

## 6. 遇到绑定缺失时

不要在 Python 里造纯 Qt 的替代品蒙混过关。先确认：

1. 类名是否拼错（`dir(Shad)` 里找）；
2. 方法是否改名（`setXxx`/`getXxx`，getter 是 `get` 前缀）；
3. 实在没有就跳过该控件，并在报告里写明「绑定缺失：ShadXxx，页面 X 的 Y 区块未实现」。

## 7. 绑定是怎么生成出来的（改生成器才有的东西）

`scripts/gen_pyside_typesystem.py` 扫描 `SHADCN_EXPORT` 类与 `Q_NAMESPACE_EXPORT` 命名空间，生成 shiboken 的 typesystem。三类条目缺一样，对应的 C++ 接口就会整体不出现在 Python 里：

| typesystem 条目 | 生成条件 | 缺了会怎样 |
| --- | --- | --- |
| `<object-type name="ShadXxx"/>` | `class SHADCN_EXPORT ShadXxx : public QWidget` | 类本身不存在 |
| `<namespace-type name="ShadXxxType">` + 若干 `<enum-type>` | `namespace ShadXxxType { Q_NAMESPACE_EXPORT … }` | 枚举与用枚举作参数的方法被跳过 |
| `<value-type name="ShadXxx"/>` | 头文件里的普通 `struct`（无 `SHADCN_EXPORT` / `Q_GADGET`） | 用该结构体作参数或返回值的方法被整体跳过（通行密钥、K 线、穿梭框、Toast 选项都踩过） |

枚举带 `Q_DECLARE_FLAGS(Xxxs, Xxx)` 时输出 `<enum-type name="Xxx" python-type="IntFlag" flags="Xxxs"/>`，这样 `ShadWindowType.ButtonFlag.StayOnTopButton | ...` 才能按位或。改完 typesystem 必须**重新 configure**（typesystem 由配置期 `execute_process` 生成，只 `--build` 不会重生成），并且 `bindings/pyside6/CMakeLists.txt` 的包装文件列表正则要包含 `value-type`，否则链接期报 `undefined symbol: init_ShadXxx`。

v1.8.5 的实际生成统计、回归检查与 `std::function` 边界见 [`docs/generated-bindings.md`](docs/generated-bindings.md)。这里的「组件迁移」是重新生成并打包原生绑定，不是改写示例页。

## 8. 参考实现

- `example/pages/example.py`：页面基类 + 布局辅助（必读）
- `example/pages/display/badge_page.py`：最简单的 3 区块页面
- `example/pages/display/card_page.py`：卡片 + 表单字段 + 底部按钮 + 子布局
- `example/pages/ai_chat_client.py`、`example/pages/ai_chat_page.py`：示例层 Qt Network + SSE 客户端，以及 AI 页的流式 Markdown、附件与图片查看器集成

## 9. 示例页转写试验（非生产）

`scripts/migrate_example_page.py` 是 2026-12-25 的受控子集试验：111 个 C++ 示例页中只有 3 页（Checkbox、Badge、Switch）可完整生成，且生成页只放在 `docs/migration-trial-samples/`，未接入注册表。它不是组件绑定生成链，也不用于生产；示例页不能靠它全量自动迁移。支持范围、108 页的阻塞点与对照检查方法见 [`docs/migration-trial.md`](docs/migration-trial.md)。
