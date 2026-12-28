"""通行密钥页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/PasskeyPage.cpp。"""

import os

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage

Shad = load()

# 状态枚举，对应匿名命名空间里的 Status
STATUS_READY = 0
STATUS_BUSY = 1
STATUS_REGISTERED = 2
STATUS_AUTHENTICATED = 3
STATUS_FAILED = 4

CHALLENGE_SIZE = 32
USER_ID_SIZE = 16

# 返回数据卡片的字段标签，与 C++ 一致（其中两个保持英文）
DATA_LABELS = (
    "凭据 ID",
    "clientDataJSON",
    "authenticatorData",
    "签名",
    "用户 ID",
    "attestationObject",
)


def _random_bytes(size):
    """对应 randomBytes：系统随机字节。"""
    return os.urandom(size)


def _update_status_text(label, state):
    """对应 updateStatusText。"""
    status = state["status"]
    if status == STATUS_READY:
        label.setText("状态: 就绪")
    elif status == STATUS_BUSY:
        label.setText("状态: 进行中")
    elif status == STATUS_REGISTERED:
        label.setText("状态: 注册成功")
    elif status == STATUS_AUTHENTICATED:
        label.setText("状态: 登录成功")
    elif status == STATUS_FAILED:
        label.setText("状态: 失败, " + state["message"])


def _set_data_values(descriptions, values):
    """对应 setDataValues：按 base64url 填充返回数据。"""
    for index in range(descriptions.count()):
        value = values[index] if index < len(values) else b""
        descriptions.setItemText(
            index,
            "-" if not value else Shad.ShadPasskey.toBase64Url(value),
        )


class PasskeyPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "通行密钥",
            "ShadPasskey：调用系统通行密钥完成注册与登录，签名交给服务器验证。",
            parent,
        )

        basic_card = self.add_section("基础用法", "调起系统通行密钥对话框")

        rp_id_input = Shad.ShadInput(self)
        rp_id_input.setText("example.com")
        rp_id_input.setPlaceholderText("域名")
        rp_id_input.setFixedWidth(FIELD_WIDTH)
        user_name_input = Shad.ShadInput(self)
        user_name_input.setText("demo@example.com")
        user_name_input.setPlaceholderText("用户名")
        user_name_input.setFixedWidth(FIELD_WIDTH)
        self.add_row(basic_card, [rp_id_input, user_name_input])

        simulation_switch = Shad.ShadSwitch("模拟模式，不调用系统通行密钥", self)
        self.add_row(basic_card, [simulation_switch])

        register_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Default, self)
        register_button.setShadIcon(Shad.ShadIconType.IconName.Fingerprint)
        register_button.setText("注册通行密钥")
        passkey_button = Shad.ShadPasskeyButton(self)
        self.add_row(basic_card, [register_button, passkey_button])

        passkey = passkey_button.passkey()
        self._passkey = passkey

        def update_register_button():
            register_button.setEnabled(
                not passkey.isBusy() and (passkey.isSimulated() or Shad.ShadPasskey.isSupported())
            )

        simulation_switch.toggled.connect(lambda checked: passkey.setSimulated(checked))
        passkey.simulatedChanged.connect(lambda _simulated: update_register_button())
        simulation_switch.setChecked(True)
        update_register_button()

        status_label = Shad.ShadLabel(self)
        status_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        status_label.setWordWrap(True)
        self.add_stretch_item(basic_card, status_label)

        data_card = self.add_section("返回数据", "发送给服务器验证的字段，base64url 编码")
        descriptions = Shad.ShadDescriptions(self)
        descriptions.setBordered(True)
        descriptions.setColumnCount(1)
        for _index, label in enumerate(DATA_LABELS):
            descriptions.addItem("", "-")
            descriptions.setItemLabel(_index, label)
        self.add_stretch_item(data_card, descriptions)

        state = {"status": STATUS_READY, "message": ""}
        update_register_button()
        _update_status_text(status_label, state)

        def on_busy_changed(busy):
            update_register_button()
            if busy:
                state["status"] = STATUS_BUSY
                _update_status_text(status_label, state)

        passkey.busyChanged.connect(on_busy_changed)

        def on_register_clicked(_checked=False):
            """对应 C++ registerButton 的 clicked：构造注册参数并调起系统通行密钥。"""
            options = Shad.ShadPasskeyRegistrationOptions()
            options.rpId = rp_id_input.text().strip()
            options.rpName = options.rpId
            options.challenge = _random_bytes(CHALLENGE_SIZE)
            options.userId = _random_bytes(USER_ID_SIZE)
            options.userName = user_name_input.text().strip()
            _set_data_values(descriptions, [])
            passkey.registerCredential(options)

        def on_authenticate_clicked(_checked=False):
            """对应 C++ passkeyButton 的 clicked：构造认证参数。"""
            options = Shad.ShadPasskeyAuthenticationOptions()
            options.rpId = rp_id_input.text().strip()
            options.challenge = _random_bytes(CHALLENGE_SIZE)
            _set_data_values(descriptions, [])
            passkey.authenticate(options)

        register_button.clicked.connect(on_register_clicked)
        passkey_button.clicked.connect(on_authenticate_clicked)

        def on_registration_finished(*args):
            state["status"] = STATUS_REGISTERED
            _update_status_text(status_label, state)
            credential = args[0] if args else None
            _set_data_values(
                descriptions,
                [
                    getattr(credential, "credentialId", b""),
                    getattr(credential, "clientDataJson", b""),
                    b"",
                    b"",
                    b"",
                    getattr(credential, "attestationObject", b""),
                ],
            )

        def on_authentication_finished(*args):
            state["status"] = STATUS_AUTHENTICATED
            _update_status_text(status_label, state)
            assertion = args[0] if args else None
            _set_data_values(
                descriptions,
                [
                    getattr(assertion, "credentialId", b""),
                    getattr(assertion, "clientDataJson", b""),
                    getattr(assertion, "authenticatorData", b""),
                    getattr(assertion, "signature", b""),
                    getattr(assertion, "userHandle", b""),
                    b"",
                ],
            )

        def on_failed(*args):
            # 第一个参数是 ShadPasskeyType::Error，C++ 版同样忽略
            state["status"] = STATUS_FAILED
            state["message"] = args[1] if len(args) > 1 else ""
            _update_status_text(status_label, state)

        passkey_button.registrationFinished.connect(on_registration_finished)
        passkey_button.authenticationFinished.connect(on_authentication_finished)
        passkey_button.failed.connect(on_failed)