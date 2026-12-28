"""由 migrate_example_page.py 从 BadgePage.cpp 的受支持子集生成（实验产物）。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()


class BadgePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "徽章",
            "ShadBadge：用于展示状态或计数的徽章。",
            parent,
        )

        variant_card = self.add_section("变体", "默认、次要、危险与描边四种变体")
        default_badge = Shad.ShadBadge("", Shad.ShadBadgeType.Default, self)
        secondary_badge = Shad.ShadBadge("", Shad.ShadBadgeType.Secondary, self)
        destructive_badge = Shad.ShadBadge("", Shad.ShadBadgeType.Destructive, self)
        outline_badge = Shad.ShadBadge("", Shad.ShadBadgeType.Outline, self)
        default_badge.setText("徽章")
        secondary_badge.setText("次要")
        destructive_badge.setText("危险")
        outline_badge.setText("描边")
        self.add_row(variant_card, [default_badge, secondary_badge, destructive_badge, outline_badge])
        icon_card = self.add_section("带图标", "图标与文字组合的徽章")
        verified_badge = Shad.ShadBadge("", Shad.ShadBadgeType.Secondary, self)
        verified_badge.setShadIcon(Shad.ShadIconType.BadgeCheck)
        tag_badge = Shad.ShadBadge("", Shad.ShadBadgeType.Outline, self)
        tag_badge.setShadIcon(Shad.ShadIconType.Tag)
        alert_badge = Shad.ShadBadge("", Shad.ShadBadgeType.Destructive, self)
        alert_badge.setShadIcon(Shad.ShadIconType.Info)
        verified_badge.setText("已认证")
        tag_badge.setText("标签")
        alert_badge.setText("警告")
        self.add_row(icon_card, [verified_badge, tag_badge, alert_badge])
        count_card = self.add_section("计数", "数字徽章")
        self.add_row(count_card, [Shad.ShadBadge("8", Shad.ShadBadgeType.Default, self), Shad.ShadBadge("99", Shad.ShadBadgeType.Destructive, self), Shad.ShadBadge("20+", Shad.ShadBadgeType.Outline, self)])
