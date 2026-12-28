"""身份验证页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/BiometricPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

# 对应匿名命名空间里的 Status 枚举
STATUS_READY = 0
STATUS_BUSY = 1
STATUS_SUCCEEDED = 2
STATUS_FAILED = 3


def _method_icon(method):
    """对应 methodIcon：按验证方式取按钮图标。"""
    icons = Shad.ShadIconType.IconName
    methods = Shad.ShadBiometricType.Method
    if method == methods.Face:
        return icons.ScanFace
    if method == methods.Password:
        return icons.LockKeyhole
    return icons.Fingerprint


def _update_status_text(label, state, method):
    """对应 updateStatusText：按状态与验证方式刷新状态文字。"""
    if state["status"] == STATUS_READY:
        label.setText(
            "状态: 没有可用的验证方式"
            if method == Shad.ShadBiometricType.Method.Unavailable
            else "状态: 就绪"
        )
    elif state["status"] == STATUS_BUSY:
        label.setText("状态: 等待验证")
    elif state["status"] == STATUS_SUCCEEDED:
        label.setText("状态: 验证通过")
    elif state["status"] == STATUS_FAILED:
        label.setText("状态: 失败, %1".replace("%1", state["message"]))


class BiometricPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "身份验证",
            "ShadBiometric：调用 Touch ID 或 Windows Hello 在本机确认本人。",
            parent,
        )

        basic_card = self.add_section("基础用法", "验证通过后再执行敏感操作")

        biometric = Shad.ShadBiometric(self)
        self._biometric = biometric

        device_owner_switch = Shad.ShadSwitch("允许改用密码或 PIN", self)
        self.add_row(basic_card, [device_owner_switch])

        verify_button = Shad.ShadButton("验证身份", Shad.ShadButtonType.Variant.Default, self)
        self.add_row(basic_card, [verify_button])

        status_label = Shad.ShadLabel(self)
        status_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        status_label.setWordWrap(True)
        self.add_stretch_item(basic_card, status_label)

        state = {"status": STATUS_READY, "message": ""}
        method = {"value": biometric.availableMethod()}

        def refresh():
            method["value"] = biometric.availableMethod()
            verify_button.setShadIcon(_method_icon(method["value"]))
            verify_button.setEnabled(method["value"] != Shad.ShadBiometricType.Method.Unavailable)
            _update_status_text(status_label, state, method["value"])

        refresh()

        def on_toggled(checked):
            biometric.setPolicy(
                Shad.ShadBiometricType.Policy.DeviceOwner
                if checked
                else Shad.ShadBiometricType.Policy.Biometrics,
            )
            state["status"] = STATUS_READY
            refresh()

        device_owner_switch.toggled.connect(on_toggled)
        verify_button.clicked.connect(lambda: biometric.authenticate("确认是你本人"))

        def on_busy_changed(busy):
            verify_button.setLoading(busy)
            if busy:
                state["status"] = STATUS_BUSY
                _update_status_text(status_label, state, method["value"])

        def on_succeeded():
            state["status"] = STATUS_SUCCEEDED
            _update_status_text(status_label, state, method["value"])

        def on_failed(error, message):
            del error
            state["status"] = STATUS_FAILED
            state["message"] = message
            refresh()

        biometric.busyChanged.connect(on_busy_changed)
        biometric.succeeded.connect(on_succeeded)
        biometric.failed.connect(on_failed)
