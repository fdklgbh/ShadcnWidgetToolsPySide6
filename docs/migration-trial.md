# 示例页迁移脚本试验（2026-12-25）

## 结论

- **能做一部分，但不是一键全量迁移。** 一个仅依赖 Python 标准库的原型
  [`scripts/migrate_example_page.py`](../scripts/migrate_example_page.py) 在 111 个 C++
  示例页中完整生成了 **3 页**：`CheckboxPage`、`BadgePage`、`SwitchPage`（3/111 ≈ 2.7%）。
  其余 108 页在第一个未覆盖构造处明确失败并给出行列号，不会静默输出错误页面。
- 这 3 页的生成文件与已有手写页对比：标题/说明、控件状态快照、布局树均相同；在
  1120×760 窗口下整窗截图**逐像素相同**。`SwitchPage` 的生成代码还实测了
  `toggled → update_status`：切换“飞行模式”，状态标签在手写版与生成版中都随选中状态变化。
- 结果说明**最机械、字段面最窄的页面可以由规则脚本整页产出**；但目前还不能把它当作
  通用 C++→Python 页面转换器。现有 109 个正式页面继续使用手写移植，未用生成文件替换，
  生成的 3 个文件只放在 `docs/migration-trial-samples/` 作为可检查的试验产物。

示例截图（生成页实际渲染）：![脚本生成的 SwitchPage](screenshots/migration-trial-switch.png)

## 逐页运行结果

| C++ 示例页 | C++ 行数 | 生成 Python 行数 | 控件快照描述符 | 布局根项 | 结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| CheckboxPage | 48 | 45 | 26 | 6 | 初始状态及像素一致 |
| BadgePage | 48 | 39 | 36 | 7 | 初始状态及像素一致 |
| SwitchPage | 48 | 41 | 25 | 6 | 初始状态及像素一致；切换信号联动一致 |

“描述符”是检查脚本为 `page` 及 `findChildren(QWidget)` 中命中的控件类型/公开属性生成的
可比较元组数（含内部子控件），不是页面对外宣称的示例控件个数。逐像素比较范围是
Windows 原生 Qt 渲染的一次默认语言初始画面，不是所有语言、主题、DPI、交互动画。

可查看生成源码：[CheckboxPage](migration-trial-samples/CheckboxPage.py)、
[BadgePage](migration-trial-samples/BadgePage.py)、
[SwitchPage](migration-trial-samples/SwitchPage.py)。

## 原型目前覆盖什么

脚本不用大模型、不用 Clang，自带最小 C++ 词法/Pratt 表达式解析器，只接受白名单构造：

- 单行构造函数签名 `ClassName::ClassName(QWidget* parent)`，直接继承 `ExampleBasePage`，
  标题/说明来自 `[] { return tr("..."); }`；
- `new ShadXxx(...)`、方法调用、已登记的 `ShadXxxType::枚举` 与少量 Qt 枚举、局部变量；
- 无参数 lambda 与 `const auto 名字 = [...]() { ... };` 形式的事件更新函数；
- `connect(sender, &Class::signal, [context,] slot)` → `.signal.connect(slot)`；
- `ExampleI18n::bind(...)`：Python 的 i18n 补丁在运行时接管文字刷新，因此把 bind 的 lambda
  主体展平到构造流程；`addSection/addRow/addItem/addStretchItem/addDescriptionWidget` 映射到
  手写页基类的 snake_case API；`tr` / `QStringLiteral` / 单参数 `QString` 转字符串字面量；
- 基本算术/逻辑/比较、三目运算以及受控的列表初始化。

这只是为试验圈定的子集，并不表示这些 C++ 语法在任意上下文中都能被正确处理。

## 剩余 108 页卡在哪里

下表按**每个页面的首个报错**粗分（同一页后面通常还叠着多类问题，所以不是最终修复工作量）。

| 首个未覆盖构造 | 页数 | 例子 |
| --- | ---: | --- |
| `const` 等局部声明/表达式关键字 | 36 | AlertDialogPage、AnchorPage |
| `for` 范围循环 / 循环体 | 11 | AvatarPage、ExpanderPage |
| 其它未实现语法（局部 struct/enum、聚合初始化等） | 10 | HoverCardPage、TabsPage |
| 字符字面量（含转义字符） | 9 | AutoCompletePage、TerminalPage |
| 模板、限定静态常量/名字 | 8 | CardPage、ChartLinePage |
| 未支持的函数调用（主要是匿名命名空间里的 `createXxx` 辅助工厂） | 7 | AccordionPage、AlertPage |
| 构造函数签名不在子集内（非 `QWidget* parent` 等） | 7 | ButtonPage、AttachmentPage |
| 带参数或其它形式的 lambda | 6 | ChartCandlestickPage、GraphViewPage |
| 赋值、自增等副作用语句 | 5 | ColorPickerPage、ListViewPage |
| 预处理指令/其它无法识别语法 | 4 | ImageViewerPage、MenubarPage |
| 其它杂项（`#`、`if`、复杂符号、`AiChatPage` 的特殊签名等） | 5 | HexViewPage、RadialProgressPage、AiChatPage |

难点不是“把 `new X` 改写成 `Shad.X`”这一步——这一步很机械，已经可做。难点是整页含
大量示例数据生成循环、多段带参数 lambda、跨局部状态的捕获与 `shared_ptr` 状态、匿名命名空间
辅助函数/结构体、枚举局部变量、`static_cast`、特殊布局/绘制代码。把这些强行规则转写
很容易得到能导入但行为不一致的页面，所以原型选择显式拒绝。

## 复现方法

在仓库根目录、已初始化 `shadcnwidgettools/` 子模块并构建原生绑定，且装有 PySide6 的环境（这里用项目 `.venv`）：

```bash
# 生成单页到 stdout，或 -o 写出
PYTHONUTF8=1 .venv/Scripts/python.exe scripts/migrate_example_page.py \
  shadcnwidgettools/ShadcnWidgetToolsExample/ExamplePage/CheckboxPage.cpp -o /tmp/CheckboxPage.py

# 对已放在 docs/migration-trial-samples/ 的 3 份产物做状态/布局/像素/信号对照
PYTHONUTF8=1 PYTHONPATH=src .venv/Scripts/python.exe scripts/check_migration_trial.py
```

检查脚本的输出（2026-12-25 实测）：

```text
PASS CheckboxPage: 26 widget descriptors, 6 layout roots, exact pixel match 1120x760
PASS BadgePage: 36 widget descriptors, 7 layout roots, exact pixel match 1120x760
PASS SwitchPage: 25 widget descriptors, 6 layout roots, exact pixel match 1120x760
PASS SwitchPage: toggled signal refreshes both generated and manual status labels
ALL MIGRATION TRIAL CHECKS PASSED
```

脚本参数错误/未支持构造退出码 2；写出成功退出码 0。`check_migration_trial.py` 需要图形
平台与应用配置，Windows 原生 Qt 环境已验证；脚本只读源码并构造可见窗口对照。
全量 111 页的首错统计由同一 `translate()` 逐页运行得到（3 页成功，其余 108 页均抛出
`MigrationUnsupported`，没有崩溃页）。

## 建议

目前不值得继续把这个手写子集扩展成完整 C++ 前端来追求 100%；Lua/Map 以外的 109 个默认
页面已经迁移完毕，继续堆 `for`/lambda/模板解析的边际收益较低。更有希望的方向是把脚本
定位为**确定性迁移助手**：负责可机械转换的构造、基类 API/枚举映射与首轮代码草案，复杂
闭包和状态逻辑交给带逐页对照测试的人工/LLM 审查；若以后还要批量生成新页面，优先考虑
Clang AST 等成熟前端，并为每页保留属性/截图/交互回归门槛。
