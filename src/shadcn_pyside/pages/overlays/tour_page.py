"""分步引导页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TourPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, add_stay_on_top_button

Shad = load()

MAX_EVENT_COUNT = 3
# 跨窗口引导中位于对话框里的步骤
CROSS_DIALOG_FIRST_STEP = 1
CROSS_DIALOG_LAST_STEP = 2


def _create_outline_button(icon, parent):
    button = Shad.ShadButton(parent)
    button.setVariant(Shad.ShadButtonType.Outline)
    button.setShadIcon(icon)
    return button


class TourPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "分步引导",
            "ShadTour：用遮罩突出页面中的组件，配合卡片逐步介绍功能，可用键盘切换步骤。",
            parent,
        )
        placement = Shad.ShadPlacementType
        icon = Shad.ShadIconType
        variant = Shad.ShadButtonType.Variant
        self._cross_dialog = None

        # 基础用法
        basic_card = self.add_section(
            "基础用法",
            "addStep 依次添加步骤，每一步指向一个组件并指定卡片方位；"
            "Esc 关闭，左右方向键切换步骤，Enter 进入下一步",
        )
        upload_button = _create_outline_button(icon.Upload, self)
        upload_button.setText("上传")
        save_button = _create_outline_button(icon.Save, self)
        save_button.setText("保存")
        more_button = _create_outline_button(icon.Ellipsis, self)
        more_button.setText("更多")
        basic_start_button = Shad.ShadButton(self)
        basic_start_button.setText("开始引导")
        basic_tour = Shad.ShadTour(self)
        basic_tour.addStep(
            upload_button, "", "", placement.Bottom, placement.Start
        )
        basic_tour.addStep(save_button, "", "", placement.Top)
        basic_tour.addStep(more_button, "", "", placement.Right)
        basic_tour.setStepText(
            0, "上传文件", "从这里选择本地文件上传，可以一次选择多个文件。"
        )
        basic_tour.setStepText(
            1, "保存修改", "编辑完成后点击保存，修改会立即生效。"
        )
        basic_tour.setStepText(
            2, "更多操作", "导出、分享、删除等不常用的操作都收在这里。"
        )
        basic_start_button.clicked.connect(lambda _checked=False: basic_tour.start())
        self.add_row(
            basic_card, [upload_button, save_button, more_button, basic_start_button]
        )

        # 无目标与遮罩选项
        option_card = self.add_section(
            "无目标与遮罩选项",
            "target 为 nullptr 时卡片显示在窗口中央；maskVisible 控制是否绘制遮罩底色，"
            "maskClosable 控制点击遮罩是否关闭引导",
        )
        mask_visible_switch = Shad.ShadSwitch(self)
        mask_visible_switch.setChecked(True)
        mask_visible_switch.setText("显示遮罩")
        mask_closable_switch = Shad.ShadSwitch(self)
        mask_closable_switch.setText("点击遮罩关闭")
        option_start_button = Shad.ShadButton(self)
        option_start_button.setText("开始引导")
        event_label = Shad.ShadLabel(self)
        event_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        option_tour = Shad.ShadTour(self)
        option_tour.addStep(None, "", "")
        option_tour.addStep(
            mask_visible_switch, "", "", placement.Bottom, placement.Start
        )
        option_tour.addStep(
            mask_closable_switch, "", "", placement.Bottom, placement.Start
        )
        option_tour.addStep(event_label, "", "", placement.Top, placement.Start)
        option_tour.setStepText(
            0,
            "欢迎使用",
            "这一步没有指定目标，卡片显示在窗口中央，按右方向键或 Enter 继续。",
        )
        option_tour.setStepText(
            1, "显示遮罩", "关闭后不再绘制半透明底色，但遮罩仍然拦截鼠标点击。"
        )
        option_tour.setStepText(
            2, "点击遮罩关闭", "开启后点击卡片以外的区域会直接结束引导。"
        )
        option_tour.setStepText(
            3,
            "事件记录",
            "这里显示 currentStepChanged、finished 与 closed 最近几次的触发情况。",
        )
        mask_visible_switch.toggled.connect(option_tour.setMaskVisible)
        mask_closable_switch.toggled.connect(option_tour.setMaskClosable)
        option_start_button.clicked.connect(lambda _checked=False: option_tour.start())

        events = []

        def update_event_label():
            if not events:
                event_label.setText("最近事件：无")
            else:
                event_label.setText("最近事件：" + ", ".join(events))

        def record_event(event):
            events.append(event)
            while len(events) > MAX_EVENT_COUNT:
                events.pop(0)
            update_event_label()

        update_event_label()
        option_tour.currentStepChanged.connect(
            lambda index: record_event("currentStepChanged(%d)" % index)
        )
        option_tour.finished.connect(lambda: record_event("finished()"))
        option_tour.closed.connect(lambda: record_event("closed()"))
        self.add_row(
            option_card,
            [mask_visible_switch, mask_closable_switch, option_start_button],
        )
        self.add_item(option_card, event_label)

        # 跨窗口引导
        cross_card = self.add_section(
            "跨窗口引导",
            "步骤目标可以在其他窗口里，在 stepAboutToShow 中打开窗口；"
            "引导期间相关窗口都盖上遮罩，卡片跟随当前步骤所在的窗口",
        )
        profile_button = _create_outline_button(icon.UserPen, self)
        profile_button.setText("编辑资料")
        share_button = _create_outline_button(icon.Share, self)
        share_button.setText("分享")
        cross_start_button = Shad.ShadButton(self)
        cross_start_button.setText("开始引导")
        cross_tour = Shad.ShadTour(self)

        cross_dialog = Shad.ShadDialog(self)
        self._cross_dialog = cross_dialog
        cross_dialog.setTitle("编辑资料")
        cross_dialog.setDescription("这个对话框是独立窗口，由页面在 stepAboutToShow 中打开。")
        add_stay_on_top_button(cross_dialog)
        name_input = Shad.ShadInput(cross_dialog)
        name_input.setPlaceholderText("输入昵称")
        cross_dialog.contentLayout().addWidget(name_input)
        confirm_button = Shad.ShadButton("", variant.Default, cross_dialog)
        confirm_button.setText("确认")
        cross_dialog.footerLayout().addWidget(confirm_button)
        confirm_button.clicked.connect(lambda _checked=False: cross_dialog.accept())

        cross_tour.addStep(
            profile_button, "", "", placement.Bottom, placement.Start
        )
        cross_tour.addStep(name_input, "", "", placement.Bottom)
        cross_tour.addStep(confirm_button, "", "", placement.Top, placement.End)
        cross_tour.addStep(
            share_button, "", "", placement.Bottom, placement.Start
        )
        cross_tour.setStepText(
            0,
            "编辑资料",
            "点击这里打开编辑资料对话框，下一步引导会跟随到对话框里。",
        )
        cross_tour.setStepText(
            1,
            "填写昵称",
            "对话框是独立的窗口，卡片与镂空随步骤切换到这个窗口上。",
        )
        cross_tour.setStepText(
            2, "确认修改", "填写完成后点击确认，对话框随之关闭。"
        )
        cross_tour.setStepText(
            3, "分享资料", "回到页面，把资料分享给其他人。"
        )

        def on_step_about_to_show(index):
            is_dialog_step = CROSS_DIALOG_FIRST_STEP <= index <= CROSS_DIALOG_LAST_STEP
            if is_dialog_step and not cross_dialog.isVisible():
                cross_dialog.setVisible(True)
            elif not is_dialog_step and cross_dialog.isVisible():
                cross_dialog.setVisible(False)

        cross_tour.stepAboutToShow.connect(on_step_about_to_show)
        cross_tour.closed.connect(lambda: cross_dialog.setVisible(False))
        cross_start_button.clicked.connect(lambda _checked=False: cross_tour.start())
        self.add_row(cross_card, [profile_button, share_button, cross_start_button])
