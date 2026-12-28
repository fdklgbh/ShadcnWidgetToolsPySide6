"""跑马灯页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/MarqueePage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Color = Shad.ShadThemeType.ThemeColor

kFastSpeed = 80
kFadeWidth = 48


class MarqueePage(ExamplePage):
    """ShadMarquee 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "跑马灯",
            "ShadMarquee：一段文字沿水平方向匀速循环滚动，用于公告与提示。",
            parent,
        )

        basic_card = self.add_section(
            "基础用法",
            "文字首尾相接铺满整个宽度，默认每秒滚动 40 像素",
        )
        basic_marquee = Shad.ShadMarquee(self)
        basic_marquee.setText(
            "ShadcnWidgetTools 新版本已发布：新增 K 线图、差异对比、跑马灯与骨架屏组件。"
        )
        self.add_stretch_item(basic_card, basic_marquee)

        direction_card = self.add_section(
            "方向与速度",
            "setReversed(true) 反向滚动，setSpeed(80) 加快速度，setGap 调整两段文字的间距",
        )
        reversed_marquee = Shad.ShadMarquee(self)
        reversed_marquee.setReversed(True)
        reversed_marquee.setSpeed(kFastSpeed)
        reversed_marquee.setColorRole(Color.MutedForeground)
        reversed_marquee.setText("系统将于今晚 23:00 至次日 01:00 进行维护，期间服务暂停。")
        self.add_stretch_item(direction_card, reversed_marquee)

        hover_card = self.add_section(
            "悬停暂停与渐隐",
            "setPauseOnHover(true) 悬停时暂停，setFadeWidth(48) 让两端渐隐",
        )
        hover_marquee = Shad.ShadMarquee(self)
        hover_marquee.setPauseOnHover(True)
        hover_marquee.setFadeWidth(kFadeWidth)
        hover_marquee.setText("把鼠标移到这里可以暂停滚动，移开后从当前位置继续。")
        self.add_stretch_item(hover_card, hover_marquee)

        overflow_card = self.add_section(
            "仅在超出时滚动",
            "setOverflowOnly(true)：文字放得下时静止显示，缩小窗口到放不下时开始滚动",
        )
        short_marquee = Shad.ShadMarquee(self)
        short_marquee.setOverflowOnly(True)
        short_marquee.setText("这段文字较短，不会滚动。")
        long_marquee = Shad.ShadMarquee(self)
        long_marquee.setOverflowOnly(True)
        long_marquee.setText(
            "这段文字较长：当组件宽度不足以完整显示全部内容时，文字会自动开始滚动，"
            "窗口足够宽时保持静止并靠起始侧显示。"
        )
        self.add_stretch_item(overflow_card, short_marquee)
        self.add_stretch_item(overflow_card, long_marquee)

        running_card = self.add_section("启停", "setRunning(false) 停止滚动并回到起点")
        running_switch = Shad.ShadSwitch(self)
        running_switch.setChecked(True)
        running_switch.setText("滚动")
        running_marquee = Shad.ShadMarquee(self)
        running_marquee.setText("关闭开关后文字停止滚动并回到起点。")
        running_switch.toggled.connect(running_marquee.setRunning)
        self.add_item(running_card, running_switch)
        self.add_stretch_item(running_card, running_marquee)

