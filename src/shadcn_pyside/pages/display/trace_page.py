"""执行记录页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TracePage.cpp。"""

from PySide6.QtCore import QTimer, QUrl

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Status = Shad.ShadTraceType.Status

kPopoverWidth = 420
kOutputMaxHeight = 256
kBuildIntervalMs = 700
kThoughtIntervalMs = 1200


def create_trace(parent):
    return Shad.ShadTrace(parent)


def add_trace_line(trace, icon, title):
    return keep(trace.addLine(icon, title))


def add_trace_collapsible(trace, icon, title):
    return keep(trace.addCollapsible(icon, title))


def add_trace_text(row, text):
    return keep(row.addText(text))


def create_output(code, variant, parent):
    block = Shad.ShadCodeBlock(code, parent)
    block.setCodeBlockSize(Shad.ShadCodeBlockType.Size.Small)
    block.setVariant(variant)
    block.setWordWrap(True)
    block.setMaximumContentHeight(kOutputMaxHeight)
    return block


def add_link_line(trace, title, url):
    line = keep(trace.addLine(Icon.Globe, title))
    line.setIndicatorIcon(Icon.ArrowUpRight)
    line.setUrl(QUrl(url))
    line.setToolTip("在浏览器中打开 {}".format(url))
    return line


NODE_OUTPUT = "$ node --version\nv24.18.0"
PNPM_OUTPUT = "$ pnpm --version\n10.33.4"


class TracePage(ExamplePage):
    """ShadTrace / ShadTraceLine / ShadTraceCollapsible 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "执行记录",
            "ShadTrace / ShadTraceLine / ShadTraceCollapsible：按行显示 agent 的执行过程，"
            "每行可展开详情或打开链接。",
            parent,
        )
        self._kept = []

        self._build_usage()
        self._build_line()
        self._build_status()
        self._build_description()
        self._build_collapsible()
        self._build_open_state()
        self._build_link()
        self._build_popover()
        self._build_group()
        self._build_sources()
        self._build_thought()
        self._build_commit()
        self._build_turn()

    def _track(self, *objects):
        self._kept.extend(objects)
        keep(*objects)
        return objects[0]

    def _build_usage(self):
        card = self.add_section("基础用法", "添加普通行与可展开的行")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        add_trace_line(trace, Icon.Search, "已搜索 frozen-lockfile")
        version_row = add_trace_collapsible(trace, Icon.Terminal, "已运行 node --version")
        output = create_output(NODE_OUTPUT, Shad.ShadCodeBlockType.Variant.Default, version_row)
        version_row.contentLayout().addWidget(output)

    def _build_line(self):
        card = self.add_section("单行", "默认不可点击，只作为文字显示")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        add_trace_line(trace, Icon.GitBranch, "已创建分支 fix/frozen-lockfile")

    def _build_status(self):
        card = self.add_section("状态", "用颜色与动画区分状态，标题也要写明状态")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        add_trace_line(trace, Icon.CircleCheck, "已运行 pnpm install")
        add_trace_line(trace, Icon.CircleAlert, "运行 pnpm lint 失败").setStatus(Status.Error)
        add_trace_line(trace, Icon.LoaderCircle, "正在运行 pnpm build").setStatus(Status.Running)
        add_trace_line(trace, Icon.Circle, "运行 pnpm test").setStatus(Status.Pending)

    def _build_description(self):
        card = self.add_section("描述", "描述显示数量、耗时或改动统计")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        edit_line = add_trace_line(
            trace, Icon.FilePen, "已编辑 components/settings/notification-preferences-form.tsx"
        )
        edit_line.setDescription("+48 −12")
        edit_line.setDescriptionMonospace(True)
        add_trace_line(trace, Icon.Terminal, "已运行 pnpm test").setDescription("14s")
        add_trace_line(trace, Icon.Search, "已搜索 useChat").setDescription("8 个结果")

    def _build_collapsible(self):
        card = self.add_section("可展开", "触发行带箭头，展开后显示详情区")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        node_row = add_trace_collapsible(trace, Icon.Terminal, "已运行 node --version")
        output = create_output(NODE_OUTPUT, Shad.ShadCodeBlockType.Variant.Default, node_row)
        node_row.contentLayout().addWidget(output)

    def _build_open_state(self):
        card = self.add_section("展开状态", "默认展开或外部控制，运行中的行自动展开")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)

        open_node_row = add_trace_collapsible(trace, Icon.Terminal, "已运行 node --version")
        output = create_output(NODE_OUTPUT, Shad.ShadCodeBlockType.Variant.Default, open_node_row)
        open_node_row.contentLayout().addWidget(output)
        open_node_row.setExpanded(True)

        pnpm_row = add_trace_collapsible(trace, Icon.Terminal, "已运行 pnpm --version")
        pnpm_output = create_output(
            PNPM_OUTPUT, Shad.ShadCodeBlockType.Variant.Default, pnpm_row
        )
        pnpm_row.contentLayout().addWidget(pnpm_output)

        pnpm_button = self._track(Shad.ShadButton("", Shad.ShadButtonType.Outline, self))
        pnpm_button.setButtonSize(Shad.ShadButtonType.Size.Small)

        def update_pnpm_button():
            pnpm_button.setText("隐藏 pnpm 输出" if pnpm_row.isExpanded() else "显示 pnpm 输出")

        pnpm_button.clicked.connect(lambda: pnpm_row.setExpanded(not pnpm_row.isExpanded()))
        pnpm_row.expandedChanged.connect(lambda _expanded: update_pnpm_button())
        update_pnpm_button()

        build_run = {"step": 0, "is_user_choice": False}
        build_row = keep(trace.addCollapsible(Icon.Terminal, ""))
        build_output = create_output("", Shad.ShadCodeBlockType.Variant.Default, build_row)
        build_row.contentLayout().addWidget(build_output)

        build_lines = [
            "$ pnpm build",
            "> next build",
            "   Creating an optimized production build ...",
            " ✓ Compiled successfully in 4.2s",
            " ✓ Generating static pages (12/12)",
        ]

        build_timer = self._track(QTimer(build_row))
        build_timer.setInterval(kBuildIntervalMs)

        def update_build_title():
            build_row.getTriggerLine().setTitle(
                "正在运行 pnpm build" if build_timer.isActive() else "已运行 pnpm build"
            )

        build_row.getTriggerLine().clicked.connect(
            lambda: build_run.__setitem__("is_user_choice", True)
        )

        def on_build_tick():
            if build_run["step"] < len(build_lines):
                build_output.appendCode(build_lines[build_run["step"]] + "\n")
                build_run["step"] += 1
                return
            build_timer.stop()
            line = build_row.getTriggerLine()
            line.setStatus(Status.Done)
            update_build_title()
            line.setDescription("4s")
            if not build_run["is_user_choice"]:
                build_row.setExpanded(False)

        build_timer.timeout.connect(on_build_tick)

        def start_build():
            build_run["step"] = 0
            build_run["is_user_choice"] = False
            build_output.setCode("")
            line = build_row.getTriggerLine()
            line.setStatus(Status.Running)
            line.setDescription("")
            build_row.setExpanded(True)
            build_timer.start()
            update_build_title()

        rerun_button = self._track(Shad.ShadButton("", Shad.ShadButtonType.Outline, self))
        rerun_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        rerun_button.setShadIcon(Icon.RotateCcw)
        rerun_button.setText("重新运行构建")
        rerun_button.clicked.connect(start_build)
        start_build()
        update_build_title()

        self.add_row(card, [pnpm_button, rerun_button])

    def _build_link(self):
        card = self.add_section("链接", "setUrl：把一行设为链接，用系统浏览器打开")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        add_link_line(
            trace,
            "Install Astro | docs.astro.build",
            "https://docs.astro.build/en/install-and-setup/",
        )

    def _build_popover(self):
        card = self.add_section("浮层", "点击可点击的行时打开浮层")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        search_line = add_trace_line(trace, Icon.Search, "已在网上搜索缓存键")
        search_line.setIndicatorIcon(Icon.ChevronRight)
        search_line.setClickable(True)
        search_popover = self._track(Shad.ShadPopover(search_line))
        search_popover.setContentWidth(kPopoverWidth)
        search_line.setDescription("3 个结果")
        search_popover.setTitle("搜索：pnpm cache key")
        search_popover.setDescription("3 个结果，按相关度排序")

        result_trace = self._track(Shad.ShadTrace(search_popover))
        search_popover.contentLayout().addWidget(result_trace)
        add_link_line(result_trace, "Caching | pnpm.io", "https://pnpm.io/cli/store")
        add_link_line(result_trace, "actions/cache | github.com", "https://github.com/actions/cache")
        add_link_line(
            result_trace,
            "Turborepo caching | turbo.build",
            "https://turbo.build/repo/docs/crafting-your-repository/caching",
        )
        search_line.clicked.connect(
            lambda: search_popover.toggle(
                search_line, Shad.ShadPlacementType.Side.Bottom, Shad.ShadPlacementType.Align.Start
            )
        )

    def _build_group(self):
        card = self.add_section("分组", "相邻的几行放在同一个 ShadTrace 中")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        add_trace_line(trace, Icon.Search, "已搜索 lockfile 设置").setDescription("4 个结果")
        add_trace_line(trace, Icon.FileText, "已读取 pnpm-workspace.yaml")
        add_trace_line(trace, Icon.Terminal, "已运行 pnpm install").setDescription("9s")

    def _build_sources(self):
        card = self.add_section("来源", "展开后显示一组来源链接")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        sources_row = add_trace_collapsible(trace, Icon.Globe, "使用了 3 个来源")
        source_list = self._track(Shad.ShadTrace(sources_row))
        sources_row.contentLayout().addWidget(source_list)
        add_link_line(
            source_list,
            "Install Astro | docs.astro.build",
            "https://docs.astro.build/en/install-and-setup/",
        )
        add_link_line(
            source_list, "create-astro | npmjs.com", "https://www.npmjs.com/package/create-astro"
        )
        add_link_line(
            source_list,
            "Settings: minimumReleaseAge | pnpm.io",
            "https://pnpm.io/settings#minimumreleaseage",
        )
        sources_row.setExpanded(True)

    def _build_thought(self):
        card = self.add_section("思维链", "子步骤依次完成，父行按子步骤汇总状态")
        thought_steps = [
            (Icon.FileText, "读取 package.json", "正在读取 package.json", "已读取 package.json"),
            (Icon.FolderSearch, "查找 next.config", "正在查找 next.config", "已找到 next.config.ts"),
            (Icon.ListChecks, "检查构建脚本", "正在检查构建脚本", "已检查构建脚本"),
        ]
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        thought_row = self._track(trace.addCollapsible(Icon.Brain, ""))
        step_trace = self._track(Shad.ShadTrace(thought_row))
        thought_row.contentLayout().addWidget(step_trace)
        step_lines = []
        for step in thought_steps:
            step_lines.append(step_trace.addLine(step[0], step[1]))
        thought_row.setExpanded(True)

        finished_steps = {"count": 0}
        count = len(thought_steps)

        def update_thought():
            for index in range(count):
                step = thought_steps[index]
                line = step_lines[index]
                if index < finished_steps["count"]:
                    line.setStatus(Status.Done)
                    line.setTitle(step[3])
                elif index == finished_steps["count"]:
                    line.setStatus(Status.Running)
                    line.setTitle(step[2])
                else:
                    line.setStatus(Status.Pending)
                    line.setTitle(step[1])
            parent_line = thought_row.getTriggerLine()
            if finished_steps["count"] < count:
                parent_line.setStatus(Status.Running)
                parent_line.setTitle(
                    "正在思考：{}".format(thought_steps[finished_steps["count"]][2])
                )
                parent_line.setDescription("")
            else:
                parent_line.setStatus(Status.Done)
                parent_line.setTitle("思考了 {} 个步骤".format(count))
                parent_line.setDescription("4s")

        thought_timer = self._track(QTimer(thought_row))
        thought_timer.setInterval(kThoughtIntervalMs)

        def on_thought_tick():
            finished_steps["count"] += 1
            update_thought()
            if finished_steps["count"] >= count:
                thought_timer.stop()

        thought_timer.timeout.connect(on_thought_tick)

        replay_button = self._track(Shad.ShadButton("", Shad.ShadButtonType.Outline, self))
        replay_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        replay_button.setShadIcon(Icon.RotateCcw)
        replay_button.setText("重新思考")

        def replay_thought():
            finished_steps["count"] = 0
            update_thought()
            thought_timer.start()

        replay_button.clicked.connect(replay_thought)
        update_thought()
        thought_timer.start()
        self.add_item(card, replay_button)

    def _build_commit(self):
        card = self.add_section("提交", "文件行显示改动行数，点击后在浮层中查看 diff")
        commit_files = [
            (
                "app/login/page.tsx",
                False,
                2,
                2,
                [
                    "   const { next } = await searchParams",
                    "-  const redirectTo =",
                    '-    next && next.startsWith("/") ? next : "/"',
                    "+  const redirectTo = safeRedirect(next)",
                    "+",
                    "   return <LoginForm redirectTo={redirectTo} />",
                ],
            ),
            (
                "lib/auth/redirect.ts",
                True,
                7,
                0,
                [
                    "+export function safeRedirect(next: string | undefined) {",
                    '+  if (!next || !next.startsWith("/") || next.startsWith("//")) {',
                    '+    return "/"',
                    "+  }",
                    "+",
                    "+  return next",
                    "+}",
                ],
            ),
        ]
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        commit_row = add_trace_collapsible(trace, Icon.GitCommitHorizontal, "已提交 a1b2c3：修复登录后的跳转")
        file_trace = self._track(Shad.ShadTrace(commit_row))
        commit_row.contentLayout().addWidget(file_trace)
        for path, is_added, additions, deletions, diff in commit_files:
            file_line = add_trace_line(
                file_trace,
                Icon.FilePlus if is_added else Icon.FilePen,
                "已添加 {}".format(path) if is_added else "已编辑 {}".format(path),
            )
            file_line.setDescription("+{} −{}".format(additions, deletions))
            file_line.setDescriptionMonospace(True)
            file_line.setIndicatorIcon(Icon.ChevronRight)
            file_line.setClickable(True)

            code = [line[1:] for line in diff]
            diff_popover = self._track(Shad.ShadPopover(file_line))
            diff_popover.setContentWidth(kPopoverWidth)
            diff_popover.setTitle(path)
            diff_popover.setDescription("{} 处新增，{} 处删除".format(additions, deletions))
            diff_block = self._track(Shad.ShadCodeBlock("\n".join(code), diff_popover))
            diff_block.setLanguage("tsx")
            for index, line in enumerate(diff):
                marker = line[0]
                if marker == "+":
                    diff_block.setLineVariant(index, Shad.ShadCodeBlockType.LineVariant.AddedLine)
                elif marker == "-":
                    diff_block.setLineVariant(index, Shad.ShadCodeBlockType.LineVariant.RemovedLine)
            diff_popover.contentLayout().addWidget(diff_block)
            file_line.clicked.connect(
                lambda _checked=False, popover=diff_popover, line=file_line: popover.toggle(
                    line, Shad.ShadPlacementType.Side.Bottom, Shad.ShadPlacementType.Align.Start
                )
            )
        commit_row.setExpanded(True)

    def _build_turn(self):
        card = self.add_section("完整回合", "三层嵌套：回合展开为步骤，步骤再展开为输出")
        trace = self._track(create_trace(self))
        self.add_stretch_item(card, trace)
        turn_row = add_trace_collapsible(trace, Icon.None_, "工作了 2 分 4 秒，1 个命令失败")
        turn_row.getTriggerLine().setStatus(Status.Error)

        turn_steps = self._track(Shad.ShadTrace(turn_row))
        turn_row.contentLayout().addWidget(turn_steps)
        reasoning_row = add_trace_collapsible(turn_steps, Icon.Brain, "思考")
        reasoning_row.getTriggerLine().setDescription("12s")
        add_trace_text(reasoning_row, "在生成项目之前，先确认安装了哪些包管理器。")

        commands_row = add_trace_collapsible(turn_steps, Icon.Terminal, "运行了 2 个命令，1 个失败")
        commands_row.getTriggerLine().setStatus(Status.Error)
        command_list = self._track(Shad.ShadTrace(commands_row))
        commands_row.contentLayout().addWidget(command_list)
        add_trace_line(command_list, Icon.Terminal, "已运行 node --version")
        failed_row = add_trace_collapsible(command_list, Icon.Terminal, "运行 pnpm --version 失败")
        failed_row.getTriggerLine().setStatus(Status.Error)
        failed_output = create_output(
            "command not found: pnpm", Shad.ShadCodeBlockType.Variant.Destructive, failed_row
        )
        failed_row.contentLayout().addWidget(failed_output)
        commands_row.setExpanded(True)

        add_trace_text(turn_row, "已安装 Node，没有安装 pnpm。接下来读取文档配置。")

        read_trace = self._track(Shad.ShadTrace(turn_row))
        turn_row.contentLayout().addWidget(read_trace)
        read_line = add_trace_line(read_trace, Icon.FileText, "已读取 apps/v4/lib/docs.ts")
        read_line.setIndicatorIcon(Icon.ChevronRight)
        read_line.setClickable(True)
        turn_row.setExpanded(True)
