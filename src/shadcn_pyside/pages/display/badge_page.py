"""徽章页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/BadgePage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()


class BadgePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("徽章", "ShadBadge：用于展示状态或计数的徽章。", parent)
        T = Shad.ShadBadgeType

        variant_card = self.add_section("变体", "默认、次要、危险与描边四种变体")
        self.add_row(
            variant_card,
            [
                Shad.ShadBadge("徽章", T.Default),
                Shad.ShadBadge("次要", T.Secondary),
                Shad.ShadBadge("危险", T.Destructive),
                Shad.ShadBadge("描边", T.Outline),
            ],
        )

        icon_card = self.add_section("带图标", "图标与文字组合的徽章")
        I = Shad.ShadIconType
        verified = Shad.ShadBadge("已认证", T.Secondary)
        verified.setShadIcon(I.BadgeCheck)
        tag = Shad.ShadBadge("标签", T.Outline)
        tag.setShadIcon(I.Tag)
        alert = Shad.ShadBadge("警告", T.Destructive)
        alert.setShadIcon(I.Info)
        self.add_row(icon_card, [verified, tag, alert])

        count_card = self.add_section("计数", "数字徽章")
        self.add_row(
            count_card,
            [
                Shad.ShadBadge("8", T.Default),
                Shad.ShadBadge("99", T.Destructive),
                Shad.ShadBadge("20+", T.Outline),
            ],
        )
