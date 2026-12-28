"""穿梭框页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TransferPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

TRANSFER_WIDTH = 560
TRANSFER_HEIGHT = 320

Icon = Shad.ShadIconType.IconName

PERMISSIONS = (
    (Icon.Eye, "查看项目"),
    (Icon.Pencil, "编辑代码"),
    (Icon.GitMerge, "合并请求"),
    (Icon.Rocket, "发布版本"),
    (Icon.Users, "管理成员"),
    (Icon.Settings, "修改设置"),
    (Icon.Trash2, "删除项目"),
)


def make_item(key, title, description="", icon=None, is_disabled=False):
    """构造 ShadTransferItem（POD 值类型）。"""
    item = Shad.ShadTransferItem()
    item.key = key
    item.title = title
    item.description = description
    if icon is not None:
        item.icon = icon
    item.isDisabled = is_disabled
    return item


def member_items():
    """对应 memberItems：20 个成员，每 3 个禁用一个。"""
    items = []
    for index in range(1, 21):
        items.append(
            make_item(
                str(index),
                "成员 %d" % index,
                "member%d@example.com" % index,
                is_disabled=index % 3 == 0,
            )
        )
    return items


def permission_items():
    """对应 permissionItems：7 条带图标的权限。"""
    return [make_item(str(index), title, icon=icon) for index, (icon, title) in enumerate(PERMISSIONS)]


class TransferPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "穿梭框",
            "ShadTransfer：在两个列表之间移动勾选的项，常用于成员与权限分配。",
            parent,
        )

        basic_card = self.add_section(
            "基础用法", "点击整行或按空格勾选，点击中间的按钮移动；禁用的项不能勾选"
        )
        member_transfer = Shad.ShadTransfer(self)
        member_transfer.setFixedSize(TRANSFER_WIDTH, TRANSFER_HEIGHT)
        member_transfer.setItems(member_items())
        member_transfer.setTargetKeys(["2", "5"])
        member_transfer.setTitles("全部成员", "项目成员")
        member_label = Shad.ShadLabel(self)
        member_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_member_label():
            member_label.setText("项目成员: %d 人" % len(member_transfer.getTargetKeys()))

        member_transfer.targetKeysChanged.connect(update_member_label)
        update_member_label()
        self.add_item(basic_card, member_transfer)
        self.add_item(basic_card, member_label)

        search_card = self.add_section(
            "搜索",
            "setSearchEnabled(true) 在列表顶部显示搜索框，按标题过滤，全选只作用于过滤后的项",
        )
        permission_transfer = Shad.ShadTransfer(self)
        permission_transfer.setFixedSize(TRANSFER_WIDTH, TRANSFER_HEIGHT)
        permission_transfer.setSearchEnabled(True)
        permission_transfer.setItems(permission_items())
        permission_transfer.setTargetKeys(["0"])
        self.add_item(search_card, permission_transfer)

        disabled_card = self.add_section("禁用", "setEnabled(false) 禁用整个穿梭框")
        enabled_switch = Shad.ShadSwitch(self)
        enabled_switch.setText("可用")
        enabled_switch.setChecked(True)
        disabled_transfer = Shad.ShadTransfer(self)
        disabled_transfer.setFixedSize(TRANSFER_WIDTH, TRANSFER_HEIGHT)
        disabled_transfer.setItems(permission_items())
        enabled_switch.toggled.connect(lambda checked: disabled_transfer.setEnabled(checked))
        self.add_item(disabled_card, enabled_switch)
        self.add_item(disabled_card, disabled_transfer)
