# v1.8.5 组件绑定重建记录

结论：这次把 C++ 组件迁移到 Python 的可行路线是**重新生成 shiboken 原生绑定并打包 wheel**。生成的是原生 C++ 库的 Python 包装，不是把组件或示例页用大模型 / 转译器改写成纯 Python。示例页由 Python 应用单独编写，不在这条自动生成链里。

## 复现

1. 拉取上游到 `v1.8.5`（`59845fa`）后，用默认的自动类表运行 `bindings/pyside6/build.ps1`：

   ```powershell
   pwsh -File bindings/pyside6/build.ps1 `
     -QtDir D:/Qt/6.10.1/msvc2022_64 `
      -PythonExe .venv/Scripts/python.exe `
     -Classes auto `
     -InstallDir F:/project/c/ShadcnWidgetTools/install/pyside610 `
     -LibBuildDir F:/project/c/ShadcnWidgetTools/build/pyside610 `
     -BindBuildDir F:/project/c/ShadcnWidgetTools/build/pyside-binding-auto
   ```

   `scripts/gen_pyside_classlist.py` 扫描安装头得到类表；`scripts/gen_pyside_typesystem.py` 生成 `global.h` 与 typesystem；shiboken 生成 wrapper，再由 Ninja 编译绑定。构建同时编译绑定目录新增的 CPython 扩展 `callback_bridge.cpp`（模块名 `_shadcn_callbacks`），它为通用生成器不会翻译的四类 `std::function` 提供窄适配；原生组件源码未改。

   **跨库版本更新时要先删除 `LibBuildDir` 和 `BindBuildDir` 再做干净构建。** 本次在原地升级时，Ninja 保留了 v1.8.1 的 `ShadTabs.cpp.obj`，而 v1.8.5 的 `ShadTabsList.h` 新增了成员；旧的 `sizeof` 分配被新构造函数写越界，导致随机的 `STATUS_HEAP_CORRUPTION`。清掉上述两个目录、重新生成 220 个构建目标后，故障消失。不要把这个增量构建目录当作可跨版本复用的产物。
2. 在仓库根目录运行新 API 回归检查与回调适配回归：`PYTHONUTF8=1 .venv/Scripts/python.exe -u scripts/check_generated_bindings.py`（`SUMMARY 11 / 11 passed`）、`PYTHONUTF8=1 .venv/Scripts/python.exe -u scripts/check_callback_adapters.py`（`SUMMARY 4 / 4 passed`）。
3. 在仓库根目录运行 `uv build --wheel --out-dir dist/pywheel` 重建带 `pyd`、`dll` 与 `_shadcn_callbacks.pyd` 的 wheel。

## 本次实测（Windows 10 x64、MSVC 2022、Qt/PySide6 6.10.1、CPython 3.12）

| 项目 | 结果 |
| --- | --- |
| 类表 | `install/pyside610/classes.txt`：150 个公开类 |
| 生成的 typesystem | 149 个 `object-type` + 8 个 `value-type`；150 个类全部在两者并集中，`ShadIcon` 以 `value-type` 暴露 |
| 枚举 | 60 个 `namespace-type`、106 个 `enum-type` |
| 编译产物（干净重建） | `ShadcnWidgetTools.pyd` 7,689,728 字节；`ShadcnWidgetTools.dll` 7,691,264 字节；`_shadcn_callbacks.pyd` 23,552 字节 |
| 重建 wheel | 5,748,323 字节；130 个 Python 模块，109 个注册页面；包内主 `pyd`、`dll` 与 `_shadcn_callbacks.pyd` 均与干净编译产物逐字节相同 |
| 隔离安装检查 | 解压最终 wheel 到临时目录，只从解压树导入；实际加载的是随包 `ShadcnWidgetTools.pyd` 与 `_shadcn_callbacks.pyd`。四类适配从 wheel 内实测：行详情工厂及其释放、动态日期预设、Toast 的 `onAction` 点击、TabView handler 的设置/替换/清除；遍历实例化全部 109 页（离屏）退出码 0。`replaceAll`、`ShadDataTable` 的 CSV 导出、`ShadProgress` 值域读写通过 |
| 稳定性复查 | 干净重建后：原生窗口启动并截取首页、标签页截图退出码 0；全 109 页单进程实例化连续 5 轮退出码 0；最小标签页原生探针 45/45 通过 |

相对 v1.8.1 的绑定，本次对比了 216 个新增公共方法名，`hasattr` 实测 215 个由自动生成的绑定直接提供；剩下一个 `ShadDataTable.setRowDetailFactory` 经 `callbacks.install()` 适配后也可调用（该函数由 `bootstrap.load()` 自动安装）。`check_generated_bindings.py` 的 11 组检查覆盖：按钮变体/下拉，日历禁用日期与格式，代码编辑器查找替换/折叠，数据表格筛选/导出/分页，日期与时间选择器，菜单动作，字段集，快捷键长度，进度条属性，步骤条与堆栈同步，以及主题动效属性/信号。`check_callback_adapters.py` 的 4 组检查覆盖下面的四类回调、异常边界与弱引用释放。

## `std::function`：绑定层适配与边界

shiboken6 的通用 typesystem 无法把 C++ `std::function` 自动翻译成 Python 可调用对象，生成器会跳过下面这些重载（日志中的 `unmatched type`）。本次没有改上游组件，也没有让生成器“理解” `std::function`；改动集中在绑定层：

- `bindings/pyside6/callback_bridge.cpp` 编译为 `_shadcn_callbacks.pyd`，负责取得 GIL、把原生指针/日期参数转成 Python 可处理的整数，并让原生 `std::function` 持有 Python 可调用对象。
- `src/shadcn_pyside/callbacks.py` 定义公开的 Python 入口、类型校验、返回值检查和保活；`bootstrap.load()` 在主绑定加载后自动调用 `callbacks.install(Shad)`。直接 `import ShadcnWidgetTools` 时不会自动安装，需要 Python 入口时请调用 `shadcn_pyside.callbacks.install(ShadcnWidgetTools)`（若用 `bootstrap.load()`，已安装，不必重复调用）。

| C++ 接口 | Python 侧用法（`Shad` 已安装适配） |
| --- | --- |
| `ShadDataTable::setRowDetailFactory(const std::function<QWidget*(int)>&)` | `table.setRowDetailFactory(factory)`，`factory(row)` 返回 `QWidget`；`None` 取消工厂。工厂在行展开时调用，返回的控件由适配层保活到 Qt 销毁它。 |
| `ShadDatePicker::addPreset(text, std::function<std::pair<QDate,QDate>()>)` | `picker.addPreset("动态", resolver)` 或 `resolver=`；零参 `resolver()` 返回两个 `QDate` 的 tuple/list，或 `None`。起始日期无效表示预设不可用，结束无效/为 `None` 表示单日；`clearPresets()` 释放回调。原有静态 `addPreset(text, Preset)` / 起止日期重载仍透传。 |
| `ShadTabView::setDetachHandler(std::function<ShadTabView*(ShadTabView*)>)` | `view.setDetachHandler(handler)`，`handler(source)` 返回接收标签的目标 `ShadTabView`；传 `None` 清除处理器并恢复默认行为。返回的新视图由适配层保活到 Qt 销毁它。 |
| `ShadToastOptions::onAction` | 把 `options.onAction` 设为无参可调用对象；读回得到原对象。复制进 `ShadToaster` 的选项共享同一回调状态，`None` 清除。 |

回调抛出的 Python 异常由 `PyErr_WriteUnraisable` 报告，不穿过 C++ 栈；该次调用按无结果处理，后续回调仍可用。日期是动态求值的，会随日期范围更新多次调用，不应假设只调用一次。适配器处理 GIL 与上述返回对象的生命周期，但调用方仍应让宿主控件/选项在 C++ 会调用回调的期间存活。

测试边界：自动回归实际执行了四类原生接口的 Python 回调、异常、替换和释放。TabView 只自动检查 handler 的安装/替换/清除；原生 OS 拖放手势是人工步骤，没有声称由自动测试完成。日志 `mjb_rejected_functions.log` 还包含大量 `tr()`、`d_func()`、私有实现等无关条目，不能把日志行数直接当成未迁移接口数。

## 迁移边界

- **组件可用 ≠ 示例页也更新了。** 原生组件库和绑定已到 v1.8.5，包版本号和侧栏显示 1.8.5；`pages/` 的 109 个页面仍以 v1.8.1 示例为基线，上游 v1.8.2–v1.8.5 对 42 个示例页的改动没有搬过来。新组件 API 可在 Python 里直接调用，不依赖示例页先更新。
- **生成的是绑定源码 + 二进制，不是纯 Python 组件。** wheel 只适用于 CPython 3.12 / Windows x64，且仍依赖 `pyside6==6.10.1`；其它平台和 Python ABI 需要分别重编。
- **`scripts/migrate_example_page.py` 不是这条生成链。** 它是早先对示例页做的受控子集转写试验，只通过 3/111 个样例，既不完整也不用于生产；见 [示例页转写试验](migration-trial.md)。
