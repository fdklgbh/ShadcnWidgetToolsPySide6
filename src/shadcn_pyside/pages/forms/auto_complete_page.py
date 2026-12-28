"""自动补全页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AutoCompletePage.cpp。"""

from PySide6.QtCore import QTimer

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage

Shad = load()

REMOTE_DELAY_MS = 400

FilterMode = Shad.ShadAutoCompleteType.FilterMode
Icon = Shad.ShadIconType.IconName
TrailingAction = Shad.ShadInputType.TrailingAction

FRAMEWORKS = [
    "Next.js",
    "SvelteKit",
    "Nuxt.js",
    "Remix",
    "Astro",
    "Angular",
    "Vue.js",
    "React Router",
    "Solid Start",
    "Qwik City",
    "Gatsby",
    "Ember.js",
]

GIT_COMMANDS = [
    "git add",
    "git branch",
    "git checkout",
    "git clone",
    "git commit",
    "git diff",
    "git fetch",
    "git log",
    "git merge",
    "git pull",
    "git push",
    "git rebase",
    "git status",
]

EMAIL_DOMAINS = ["gmail.com", "outlook.com", "qq.com", "163.com"]

REMOTE_CITIES = [
    "Beijing",
    "Shanghai",
    "Shenzhen",
    "Guangzhou",
    "Hangzhou",
    "Chengdu",
    "Hong Kong",
    "Taipei",
    "Tokyo",
    "Osaka",
    "Seoul",
    "Singapore",
    "Sydney",
    "San Francisco",
    "Seattle",
]


def _create_auto_complete(placeholder, parent):
    auto_complete = Shad.ShadAutoComplete(parent)
    auto_complete.setFixedWidth(FIELD_WIDTH)
    auto_complete.setTrailingAction(TrailingAction.ClearAction)
    auto_complete.setPlaceholderText(placeholder)
    return auto_complete


class AutoCompletePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "自动补全",
            "ShadAutoComplete：输入时在下方弹出建议，方向键切换，回车或点击选中。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "setOptions 设置选项，默认按模糊匹配过滤并按相关度排序"
        )
        framework_input = _create_auto_complete("输入框架名称", self)
        framework_input.setLeadingIcon(Icon.Search)
        framework_input.setOptions(FRAMEWORKS)
        selected_label = Shad.ShadLabel(self)
        selected_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        selected_label.setText("选中的建议: 无")

        def on_option_selected(text, index):
            del index
            selected_label.setText("选中的建议: " + text)

        framework_input.optionSelected.connect(on_option_selected)
        self.add_item(basic_card, framework_input)
        self.add_item(basic_card, selected_label)

        # 前缀匹配
        prefix_card = self.add_section(
            "前缀匹配", "setFilterMode(Prefix)：只显示以输入文字开头的选项，忽略大小写"
        )
        command_input = _create_auto_complete("输入 git 命令", self)
        command_input.setFilterMode(FilterMode.Prefix)
        command_input.setOptions(GIT_COMMANDS)
        self.add_item(prefix_card, command_input)

        # 动态选项
        email_card = self.add_section(
            "动态选项",
            "setFilterMode(NoFilter)：在 searchTextChanged 中按输入生成选项，例如补全邮箱域名",
        )
        email_input = _create_auto_complete("输入邮箱", self)
        email_input.setFilterMode(FilterMode.NoFilter)
        email_input.setLeadingIcon(Icon.Mail)

        def on_email_text_changed(text):
            at_index = text.find("@")
            name = text[:at_index] if at_index >= 0 else text
            domain_prefix = text[at_index + 1 :] if at_index >= 0 else ""
            options = []
            if name:
                for domain in EMAIL_DOMAINS:
                    if domain.lower().startswith(domain_prefix.lower()):
                        options.append(name + "@" + domain)
            email_input.setOptions(options)

        email_input.searchTextChanged.connect(on_email_text_changed)
        self.add_item(email_card, email_input)

        # 远程搜索
        remote_card = self.add_section(
            "远程搜索",
            "输入后延迟 400ms 返回结果，模拟网络请求；结果返回时建议列表自动刷新",
        )
        city_input = _create_auto_complete("搜索城市", self)
        city_input.setFilterMode(FilterMode.NoFilter)
        city_input.setLeadingIcon(Icon.MapPin)
        remote_timer = QTimer(city_input)
        remote_timer.setSingleShot(True)
        remote_timer.setInterval(REMOTE_DELAY_MS)

        def on_remote_timeout():
            query = city_input.text().strip()
            options = [
                city
                for city in REMOTE_CITIES
                if query and query.lower() in city.lower()
            ]
            city_input.setOptions(options)

        remote_timer.timeout.connect(on_remote_timeout)
        city_input.searchTextChanged.connect(lambda text: remote_timer.start())
        self.add_item(remote_card, city_input)

        # 错误态
        invalid_card = self.add_section(
            "错误态", "继承 ShadInput，setInvalid(true) 等接口同样可用"
        )
        invalid_input = _create_auto_complete("输入框架名称", self)
        invalid_input.setOptions(FRAMEWORKS)
        invalid_input.setInvalid(True)
        self.add_item(invalid_card, invalid_input)
