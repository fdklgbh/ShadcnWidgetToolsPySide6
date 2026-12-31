# 每日检查上游、按需编译与 GitHub Release

[上游发布工作流](../.github/workflows/upstream-release.yml) 每天检查子模块上游；**出现新的上游版本，或当前版本尚无 GitHub Release 时，会编译和发布**。版本已同步且已有同名 Release 时，同版本上游新提交只更新子模块指针；无变化则结束。编译、onefile 打包和真实安装验收沿用各自的现有脚本。

## 1. 每天检查什么、各分支做什么

- 定时：每天 **UTC 20:00（北京时间次日 04:00）**；GitHub 的计划任务可能排队延后。
- 手动：**Actions → Daily upstream release → Run workflow**。手动触发的默认规则与定时相同。
- 只有提交到仓库默认分支并启用 Actions 后才会运行；本地存在工作流文件不等于已经发布过任何东西。

`prepare` job 从子模块上游仓库的 `origin main` 获取最新提交 SHA 与该提交 `CMakeLists.txt` 的 `project(ShadcnFramework VERSION x.y.z …)`；`pyproject.toml` 的当前版本是已同步版本，gitlink 是当前固定的子模块提交。决策由纯 Python 脚本 [`plan_upstream_update.py`](../scripts/plan_upstream_update.py) 作出：

| 上游版本与当前版本 | 当前版本 `v<version>` Release | gitlink 状态 | 动作 | 编译？ |
| --- | --- | --- | --- | --- |
| 上游更高 | 不要求 | 任意 | 更新子模块和全部版本字段，提交并推送，再编译发布 | 是 |
| 相同 | 不存在 | SHA 相同 | 版本已同步但未发布：按当前提交补做编译并发布 | 是 |
| 相同 | 不存在 | SHA 不同 | 更新子模块到上游同版本提交并推送，再编译该提交并发布 | 是 |
| 相同 | 已存在 | SHA 不同 | **只**更新子模块 gitlink 并提交推送，不重编已发布版本 | 否 |
| 相同 | 已存在 | SHA 也相同 | 没有变化，结束 | 否 |
| 当前版本更高 | 任意 | 任意 | 不降级、不改文件、不编译、不自动发布本地版本 | 否 |

版本按点分数字逐段比较（如 `1.10.0 > 1.9.9`），必须为纯数字点分形式。Release tag 为 `v<version>`，例如 `v1.8.6`。`prepare` 在决策前用工作流内置的 `GITHUB_TOKEN` 调 GitHub REST 的 `GET /repos/{owner}/{repo}/releases/tags/v<current>`，由 [`github_release_state.py`](../scripts/github_release_state.py) 查询当前版本是否已发布。**明确 HTTP 404 才视为不存在**；权限不足、限额、服务端错误、网络失败或响应异常都会令 `prepare` 失败，不把查询故障当作缺失而重编，也不当作已发布而跳过。上游更高或本地版本更高时，查询结果不改变动作。

因此，已发布且版本未变的同版本新提交仍只跟踪子模块，不占用构建资源；但一次运行在编译或发布前失败、版本已同步却没有 Release 时，重新触发工作流（定时或手动）会判定 `publish-missing-release` 并补做编译、测试和发布，不再依赖该次失败运行的 **Re-run failed jobs**。Release 真正创建成功后，后续同版本运行才会回到只更新子模块或 `up-to-date`。

### 1.1 新版本：同步版本并生成发布提交

- 白名单包括子模块 gitlink 与本仓库版本元数据：三个 `pyproject.toml` 的 `[project].version`、两个 `__init__.py` 的 `__version__`、`uv.lock` 的三条工作区包版本，共六个文件八处字段及一个 gitlink。CMake 源码不改，子模块只是固定到上游提交。
- [`sync_upstream_version.py`](../scripts/sync_upstream_version.py) 在内存中校验并准备所有替换，缺字段或重复匹配即失败；随后 `uv lock`，校验 `git diff --name-only` 只能是白名单、`git diff --check` 通过。
- 只有 `prepare` 持有 `contents: write`；用内置 `GITHUB_TOKEN` 以 `github-actions[bot]` 提交 `chore: sync upstream v<version>`，不强推。推送失败即结束；推送成功后即使后续构建失败，也不会把未验证产物发布出去。

### 1.2 同版本但尚无 Release：补做编译与发布

- sha 相同：不改版本、不额外提交，输出 `publish-missing-release`（`build=true`、`update_version=false`、`update_submodule=false`）。`prepare` 把当前提交当作编译提交，下游走完整的构建、九组回归、打包、隔离安装验收和发布。
- sha 不同：先把子模块固定到上游 main 的同版本新提交，父仓库唯一改动是 `shadcnwidgettools` gitlink；提交 `chore: update upstream submodule v<version> (<短SHA>)` 并推送默认分支后，输出同一模式且 `update_submodule=true`。下游从该新提交编译，不修改版本字段。
- 这个分支只在当前版本尚无已发布 Release 时触发；检查与构建之间若被外部抢先创建同名 Release，发布步骤仍会拒绝覆盖，不会静默重传。

### 1.3 同版本且已有 Release：只跟进子模块新提交

固定到上游 main 的 `UPSTREAM_SHA`，父仓库唯一的改动必须是 `shadcnwidgettools` gitlink。提交 `chore: update upstream submodule v<version> (<短SHA>)` 并推送默认分支；不改版本字段、不跑 Windows 构建、不创建 Release。若上游之后又升版本，新版本构建会包含当时 main 的提交并同时更新版本。

### 1.4 无变化：正常结束

仅当上游版本与当前相同、gitlink 与上游 main 相同且当前版本已有 GitHub Release 时，`prepare` 输出 `up-to-date` 与 `build=false`、`update_version=false`、`update_submodule=false`；`build` 与 `publish` 均被跳过。

## 2. 新版本或缺 Release 时执行的编译、测试与验收

`build` 固定 Windows x64、Python 3.12、uv 0.13.13、Qt 6.10.1（`win64_msvc2022_64` + `qtshadertools`）、Nuitka 4.4.4；权限仅 `contents: read`，checkout 上一步提交的准确 SHA 和递归子模块。

1. `uv sync --frozen` 后由 [`build.ps1`](../bindings/pyside6/build.ps1) 从子模块 C++ 源码编译库与 shiboken 绑定。打包**之前**依次运行回归，任何非零退出即停止：

   | 脚本 | 验证内容 |
   | --- | --- |
   | `check_release_automation.py` | 按版本、gitlink 与 GitHub Release 状态决定编译或仅跟踪、Release 查询错误处理、同步的原子性/幂等性/白名单、覆盖报告门禁（离线固定数据）、全新构建时类清单生成顺序及脚本编码 |
   | `check_binding_member_audit.py` | 成员级审计的 shiboken 表解析、重载/形参与返回类型匹配、缺失与错型检测、已知缺口门禁、发布报告集成（离线固定数据） |
   | `check_package_version.py` | 上游 CMake、三套元数据、`__version__`、锁文件、已安装版本一致 |
   | `check_top_level_loading.py` | 顶层导入不预载、原生项按需加载、真实 Qt 控件构造与回调 |
| `check_single_instance.py` | 上游单实例库已启用并绑定：真实独立子进程通信、二进制/NUL 消息、隐藏窗口恢复、释放后重新获锁 |
   | `check_generated_bindings.py` | 本次生成绑定暴露的 API/属性与固定检查 |
   | `check_callback_adapters.py` | 四类 `std::function` 的 Python 回调桥接与生命周期 |
   | `check_designer_integration.py` | 当前注册目录与包装类可构造、真实 `uic.exe` 编译并实例化全部包装 |
   | `check_package_split.py` | 库、示例、Designer 三包的包边界与 wheel/sdist 清单 |

   构建脚本把 C++ 库与绑定的配置/编译分别写成构建目录内的 ASCII `.cmd`，由 PowerShell 调用。每份批处理先 `call vcvars64.bat`、前置 Ninja，再显式传 `-DCMAKE_C_COMPILER=cl.exe -DCMAKE_CXX_COMPILER=cl.exe`，逐步检查 `errorlevel`；不依赖 `pwsh` 对整条带引号命令的转义，也不会在 runner 同时装有 MinGW 时把 Qt MSVC 库交给 GCC 编译和 MinGW ld 链接。脚本保留 UTF-8 BOM（Windows PowerShell 5.1 解析中文注释所需）。

   绑定编好后，工作流还用 `uv run --no-sync --with libclang==18.1.1` 运行 [`audit_binding_members.py`](../scripts/audit_binding_members.py)。它用 libclang 读取本次编译所用的真实头文件，解析 shiboken 的签名/属性表和对应原生模块，再与运行时可访问性核对，输出 `build/binding-audit.json` 与 Markdown。可选模块登记在 [optional_bindings.json](../bindings/pyside6/optional_bindings.json)；`build.ps1` 据此开启上游选项、编译并把静态库链入主绑定，审计也从同一份清单取额外的头目录与类名，不要求调用方另传 `--extra-header-dir`。门禁显式传 `--allow-known-gaps`，只允许已登记并逐项披露的缺口；未登记缺口、错型或元数据错误仍失败（不带该参数时，有已知缺口也会失败）。

2. 生成公开的库 wheel，以及内部验收用 Designer wheel、内部打包用示例 wheel。后两者**不进入上传 artifact，也不是 GitHub Release 附件**；示例 wheel 只作为下一步 onefile 的输入。
3. 由 [`build_designer_onefile.py`](../scripts/build_designer_onefile.py) 生成便携 `shadcn-designer.exe`，然后用 `check_designer_onefile.py` 校验 x64 GUI PE，在隔离宿主环境路径的运行中加载随包 PySide6/原生绑定、注册全部当前包装类，并确认退出后清理解包目录。
4. 由 [`build_example_onefile.py`](../scripts/build_example_onefile.py) 把示例 wheel 和最小便携 Qt Widgets/Network 运行时装进 `dist/example/shadcn-example.exe`；[`check_example_onefile.py`](../scripts/check_example_onefile.py) 隔离宿主路径，核对回退后的短侧栏品牌、保留的完整窗口标题、全部 109 页可构建且未跳过，再以随包 Python 离屏启动并验证整窗截图。
5. 新建 `build/release-venv`，安装 `pyside6==6.10.1`、`libclang==18.1.1`、刚生成的库 wheel 和内部验收用 Designer wheel；用该环境的 Python 重跑顶层加载检查，再以 `--use-installed-runtime` 重跑成员级审计（结果写 `build/binding-audit-installed.json`），最后由报告生成器核对安装路径、元数据版本、原生模块哈希和成员审计门禁。这样安装后的 wheel 是实际被审计的对象，源码目录导入不能冒充安装验收。
6. 只暂存五个交接文件供 `actions/upload-artifact@v7` 传给 `publish`：库 wheel、两个 onefile、自动生成的 `release-info.md`、成员审计 JSON；必须恰有五个，且明确断言其中不能有 `shadcn_designer-*.whl` 或 `shadcn_example-*.whl`。

本地可先单独运行不需要完整 Windows 构建的自动化单测和便携成品检查（其余构建后回归见 [README](../README.md) 第 6 节）：

```powershell
uv run python scripts/check_release_automation.py
uv run python scripts/check_binding_member_audit.py
uv run --with libclang==18.1.1 python scripts/audit_binding_members.py --allow-known-gaps --output build/binding-audit.json --markdown build/binding-audit.md
uv run --with nuitka==4.4.4 --with zstandard python scripts/build_designer_onefile.py
uv run python scripts/check_designer_onefile.py
# 先按 README 第 12.1 节构建示例 wheel；两项检查通过后再启动成品做真实窗口验收
uv run --with nuitka==4.4.4 --with zstandard python scripts/build_example_onefile.py
uv run python scripts/check_example_onefile.py
```

`check_release_automation.py` 和 `check_binding_member_audit.py` 是离线单测；前者用模拟响应覆盖 Release 查询的 404、权限/服务错误和网络失败，后者用固定 wrapper 表和仿真元数据注入缺失/错型，不访问 GitHub API。`check_single_instance.py` 则实际创建 Qt 应用、首实例和独立次进程，不是模拟；这些本地检查仍不能替代真实构建上的成员审计或 GitHub 上的实际运行。

## 3. Release 内容与实测覆盖报告

`publish` 只在所有构建、测试、打包与安装验收通过后才运行，并具有创建 Release 的 `contents: write`；`prepare` 的写权限仅用于推送同步提交，`build` 只读。下载 artifact 后核对库 wheel 恰一份，`shadcn_designer-*.whl`、`shadcn_example-*.whl` 均零份；交接目录恰五个文件。再次检查同名 tag/Release 不存在，然后 `gh release create` 创建 `v<version>`，目标是实际编译提交、标为 latest。

- **GitHub Release 的四个下载附件**：`shadcn-<version>-cp312-cp312-win_amd64.whl`、`shadcn-designer.exe`、`shadcn-example.exe` 与机器可读的 `binding-audit.json`。审计文件记录每个成员的声明、wrapper 签名和逐项核对状态；不发布内部 Designer/示例 wheel。
- **Release 正文**：自动生成的 `release-info.md`，通过 `--notes-file` 写入，不再重复作为下载附件。
- 正常流程不会出现「当前版本 `1.8.5`、却已有 `v1.9.0` Release」；若仓库历史被回退或外部意外创建了同名 Release，`publish` 会拒绝覆盖或重传，不放宽为强制更新。

[`gen_release_notes.py`](../scripts/gen_release_notes.py) 报告本次版本/上游 SHA/仓库提交、库 wheel 与两个 onefile 的名称/大小/SHA-256，以及类级和成员级覆盖清单。报告自身是发布正文，无法在正文中自列自己的哈希。`--member-audit` 只接受已在隔离 venv 运行、`runtime_mode=installed`、原生模块哈希与生成 wrapper 一致的成员审计，并再次核对导出/绑定名单与头文件一致。

### 3.1 Wheel：类级与成员级绑定覆盖

- 类级章节扫描安装头文件带 `SHADCN_EXPORT` 的公开类，核对生成器计划清单、构建后原生模块的 `hasattr` 与安装类清单；列已绑定类名单和逐个未绑定原因。当前上游公开导出类 151 个、绑定 150 个；未绑定 `ShadFlowLayout` 的原因是基类 `QLayout` 的布局项所有权问题，Python 侧提供 `FlowLayout`。另显式绑定非 `SHADCN_EXPORT` 的可选单实例类 `ShadSingleInstance`，不计入导出类分母；当前运行时实际可导入类为 151 个。类级检查本身只证明类名存在，不能代替下一节的成员证据。
- 硬错误包括计划选中却没有绑定、运行时出现计划外类、未绑定且无明确原因、类清单与头文件不一致、安装/原生版本不一致。

#### 3.1.1 成员级 API 审计

- **声明侧**：以 libclang 实际解析本次编译所用头文件；构造/普通成员、访问级别、静态性、虚函数、删除声明、公开字段、`Q_PROPERTY` 的 READ/WRITE/NOTIFY 和 `Q_SIGNALS` 都从源码取得。析构不计作可调方法，已删除声明和不暴露的受保护成员单列，不算作公开缺口。
- **生成侧**：读取 shiboken 实际生成的 `*_wrapper.cpp` 中未压缩的明文签名表与 `PropertyStrings`。同名重载逐签名匹配参数个数、参数名、可映射的参数类型、默认值有无、静态性与返回类型；不是按方法名去重计数。签名经过 Python 适配层或 shiboken 输出参数的条目单独列明，未获解释的缺失/错型进入待审并使门禁失败。
- **运行时侧**：实际加载原生模块，核对已生成的方法/构造函数可调用、信号类属性与 Qt `metaObject` 元方法的名称及参数个数、属性能由 getter/setter 与 Qt 元数据访问。发布前又在隔离 venv 中只审计刚安装 wheel 运行时，报告必须标记 `installed`，运行时原生模块 SHA-256 必须与生成 wrapper 的产物一致。已知未绑定类和已知缺口要显式登记原因；不默许任何新的类/成员缺口。
- **当前结果（1.8.6 本地构建实跑，启用单实例库后，非云端新版本运行）**：151 个上游公开导出类中 150 个已绑定；另显式绑定的非导出独立类 `ShadSingleInstance` 可用，暴露全部 6 项公开可调用成员与 `messageReceived` 信号；辅助结构 `ShadToastOptions` 1/1 可用。运行时实际已绑定的 151 个类内 3346 项公开可调用成员全部覆盖（原始生成 3340 + Python 回调适配 3 + 输出参数投影 3），未覆盖 0；Q_PROPERTY 608/608，Q_SIGNALS 216/216，字段 7/7。另有 3 项说明性受保护成员未生成。唯一登记的类级例外 `ShadFlowLayout` 的 15 个成员都不可调用，已逐项说明原因；未知类/成员缺口为 0。上述数字来自源码绑定与 `build/binding-audit.json`；发布流程还会对隔离安装后的 wheel 重跑审计。完整名单和每项声明/生成签名见发布附件 `binding-audit.json`。
- **可访问性的边界**：PySide6 6.10.1 的 `Q_PROPERTY` 不生成 Python 类描述符，这是原生 Qt 绑定的通式；用 `getVariant()/setVariant()` 访问器或 `QObject.property("variant")`、`setProperty("variant", value)` 使用属性。审计核对签名结构、元数据和可访问性，**不是对每个重载的每个运行路径做行为测试**；行为正确性仍由真实控件回归、Designer/uic 验收与人工抽查覆盖。

### 3.2 Designer：注册覆盖与未生成清单

- 已进入控件盒的类和分组来自实际 `shadcn_designer.registry.WIDGET_SPECS`；当前 116 个、7 组。
- 列出已绑定但未在注册表的每个类及原因：现有明确不注册项来自 `EXCLUDED_WIDGETS`（非 QWidget、抽象、需宿主参数、模态框、浮层、应用窗口等）；上游新增并能绑定但未制作预览包装的类会单列为「尚未纳入 Designer 注册目录」，不谎称为明确排除。当前 34 个未生成。
- 上游新绑定类会自动进入库 wheel，但不会擅自生成 Designer 预览/包装；新增未登记类如实列在清单中，不阻止库发布。注册/排除表冲突、指向未绑定类、计划漏项及版本不一致则阻止发布。
- 覆盖报告生成器发现硬错误或缺少库 wheel/exe 时仍尽量写报告供排查，但返回非零；CI 阻止后续暂存及发布。

## 4. 首次启用与人工边界

1. 提交并推送包含工作流、决策/同步/报告脚本与回归的改动到默认分支。
2. 启用 Actions，确认工作流有 `contents: write`。bot 向默认分支推送可能需要允许该工作流或调整默认分支保护；无需把个人 PAT 存入仓库。
3. 手动运行并检查 `prepare` 决策日志、`build` 的测试、artifact 内恰三个交接文件、Release 二进制附件与正文。没有新版本且当前版本已有 Release 时，build/publish 被跳过是正常行为；**若当前版本尚无 Release，`prepare` 应选择 `publish-missing-release`，不能再直接跳过**。
4. 自动回归不等同于真实 Designer GUI 拖放验收、所有控件视觉验收，或一台完全没有 Python/Qt 的 Windows 机器验收；这些仍需人工抽查。
