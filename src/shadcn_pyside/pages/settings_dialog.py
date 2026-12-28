"""设置对话框：1:1 移植 ShadcnWidgetToolsExample/SettingsDialog.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QWidget

from shadcn_pyside import i18n
from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import add_stay_on_top_button, keep

Shad = load()

DIALOG_WIDTH = 760
FIELD_SPACING = 12
COLUMN_GAP = 32
SECTION_GAP = 24
RADIUS_OPTIONS = (0, 6, 10, 14)
BASE_COLOR_NAMES = ("neutral", "zinc", "slate", "stone", "gray")
MAX_TRANSITION_DURATION = 1000
TRANSITION_DURATION_STEP = 50
SLIDER_WIDTH = 160
SLIDER_GAP = 8
VALUE_WIDTH = 56
MAX_PERCENT = 100
OPACITY_STEP = 5
MAX_BLUR_RADIUS = 200
BLUR_RADIUS_STEP = 10

TOAST_POSITION_NAMES = ("左上", "顶部居中", "右上", "左下", "底部居中", "右下")
WINDOW_EFFECT_NAMES = ("无", "壁纸模糊", "背景模糊", "亚克力", "云母", "云母 Alt", "液态玻璃")

SingleMode = Shad.ShadToggleGroupType.SelectionMode.Single
ThemeMode = Shad.ShadThemeType.ThemeMode
BaseColor = Shad.ShadThemeType.BaseColor
PageTransitionStyle = Shad.ShadThemeType.PageTransitionStyle
Collapsible = Shad.ShadSidebarType.Collapsible
Effect = Shad.ShadWindowType.Effect
Position = Shad.ShadToastType.Position


def duration_text(msecs):
    return "%d ms" % msecs


def percent_text(percent):
    return "%d%%" % percent


def pixel_text(pixels):
    return "%d px" % pixels


def create_choice_group(texts, current_index, parent, on_selected):
    group = Shad.ShadToggleGroup(SingleMode, parent)
    group.setVariant(Shad.ShadToggleType.Variant.Outline)
    for _text in texts:
        group.addItem("")
    for index, text in enumerate(texts):
        group.itemAt(index).setText(text)
    group.setCurrentIndex(current_index)
    state = {"selected": current_index}

    def on_changed(index):
        if index < 0:
            if state["selected"] >= 0:
                group.setCurrentIndex(state["selected"])
            return
        state["selected"] = index
        on_selected(index)

    group.currentIndexChanged.connect(on_changed)
    keep(group)
    return group


def create_combo_box(texts, current_index, parent):
    combo = Shad.ShadComboBox(parent)
    combo.addItems(list(texts))
    combo.setCurrentIndex(current_index)
    keep(combo)
    return combo


def create_field(label, control, parent):
    field = Shad.ShadField("", control, parent)
    field.setOrientation(Shad.ShadFieldType.Orientation.Horizontal)
    field.setLabel(label)
    keep(field)
    return field


def create_value_slider(value, maximum, step, parent, fmt, on_changed):
    control = QWidget(parent)
    layout = QHBoxLayout(control)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(SLIDER_GAP)
    slider = Shad.ShadSlider(Qt.Orientation.Horizontal, control)
    slider.setRange(0, maximum)
    slider.setSingleStep(step)
    slider.setPageStep(step)
    slider.setValue(value)
    slider.setFixedWidth(SLIDER_WIDTH)
    value_label = Shad.ShadLabel(fmt(value), control)
    value_label.setColorRole(Shad.ShadThemeType.MutedForeground)
    value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    value_label.setFixedWidth(VALUE_WIDTH)
    layout.addWidget(slider)
    layout.addWidget(value_label)

    def on_value_changed(new_value):
        value_label.setText(fmt(new_value))
        on_changed(new_value)

    slider.valueChanged.connect(on_value_changed)
    keep(slider, value_label, layout, control)
    return control


def create_section(legend, fields, parent):
    section = Shad.ShadFieldSet("", "", parent)
    section.setLegend(legend)
    group = Shad.ShadFieldGroup(section)
    group.setSpacing(FIELD_SPACING)
    for field in fields:
        group.addWidget(field)
    section.addWidget(group)
    keep(section, group)
    return section


class SettingsDialog(Shad.ShadDialog):
    def __init__(self, sidebar=None, toaster=None, parent=None):
        super().__init__(parent)
        add_stay_on_top_button(self)
        self.resize(DIALOG_WIDTH, self.height())
        if parent is not None:
            window = parent.window()
            if window is not None:
                self.setMinimumHeight(window.height())
        self.setTitle("设置")
        self.setDescription("修改后立即生效。")

        theme = Shad.ShadTheme.getInstance()

        base_color_combo = create_combo_box(
            BASE_COLOR_NAMES, int(theme.getBaseColor()), self
        )

        def on_base_color_changed(index):
            if index >= 0:
                # 顺序与 ShadThemeType::BaseColor 一致（Neutral/Zinc/Slate/Stone/Gray）
                theme.setBaseColor(Shad.ShadThemeType.BaseColor(int(index)))

        base_color_combo.currentIndexChanged.connect(on_base_color_changed)

        def theme_index():
            if theme.isFollowSystemTheme():
                return 2
            return 1 if theme.isDark() else 0

        def on_theme_selected(index):
            if index == 2:
                theme.setFollowSystemTheme(True)
                return
            theme.setThemeMode(ThemeMode.Dark if index == 1 else ThemeMode.Light)

        theme_group = create_choice_group(
            ("浅色", "深色", "跟随系统"), theme_index(), self, on_theme_selected
        )

        radius_names = tuple(str(radius) for radius in RADIUS_OPTIONS)
        radius_index = (
            RADIUS_OPTIONS.index(theme.getBaseRadius())
            if theme.getBaseRadius() in RADIUS_OPTIONS
            else 0
        )

        def on_radius_selected(index):
            theme.setBaseRadius(RADIUS_OPTIONS[index])

        radius_group = create_choice_group(
            radius_names, radius_index, self, on_radius_selected
        )

        language_combo = create_combo_box(
            tuple(name for _code, name in i18n.LANGUAGES), i18n.current_index(), self
        )

        def on_language_changed(index):
            if index < 0:
                return
            # 语言切换要重建界面才会生效（C++ 由 ExampleI18n::bind 原地刷新）
            if i18n.set_language(i18n.LANGUAGES[index][0]):
                # 父窗口是主窗口；self.window() 返回对话框自身（对话框也是独立窗口）
                window = self.parent()
                reload_window = getattr(window, "reload_for_language", None)
                if reload_window is not None:
                    reload_window()

        language_combo.currentIndexChanged.connect(on_language_changed)

        appearance_fields = [
            create_field("语言", language_combo, self),
            create_field("主题", theme_group, self),
            create_field("基色", base_color_combo, self),
            create_field("圆角", radius_group, self),
        ]

        def effect_percent():
            return round(theme.getWindowEffectOpacity(theme.getWindowEffect()) * MAX_PERCENT)

        def on_opacity_changed(percent):
            theme.setWindowEffectOpacity(
                theme.getWindowEffect(), float(percent) / MAX_PERCENT
            )

        opacity_control = create_value_slider(
            effect_percent(), MAX_PERCENT, OPACITY_STEP, self, percent_text, on_opacity_changed
        )
        blur_control = create_value_slider(
            theme.getWindowEffectBlurRadius(),
            MAX_BLUR_RADIUS,
            BLUR_RADIUS_STEP,
            self,
            pixel_text,
            theme.setWindowEffectBlurRadius,
        )
        surface_opacity_control = create_value_slider(
            round(theme.getWindowEffectSurfaceOpacity() * MAX_PERCENT),
            MAX_PERCENT,
            OPACITY_STEP,
            self,
            percent_text,
            lambda percent: theme.setWindowEffectSurfaceOpacity(
                float(percent) / MAX_PERCENT
            ),
        )

        effects = [
            Effect(index)
            for index in range(len(WINDOW_EFFECT_NAMES))
            if Shad.ShadTheme.isWindowEffectSupported(Effect(index))
        ]

        def update_effect_controls(*_args):
            current = theme.getWindowEffect()
            opacity_control.setEnabled(current != Effect.NoEffect)
            blur_control.setEnabled(current == Effect.Wallpaper)
            surface_opacity_control.setEnabled(current != Effect.NoEffect)

        effect_combo = create_combo_box(
            [WINDOW_EFFECT_NAMES[int(effect)] for effect in effects],
            effects.index(theme.getWindowEffect()) if theme.getWindowEffect() in effects else 0,
            self,
        )

        def on_effect_changed(index):
            if index < 0:
                return
            theme.setWindowEffect(effects[index])
            opacity_slider = opacity_control.findChild(Shad.ShadSlider)
            if opacity_slider is not None:
                opacity_slider.setValue(effect_percent())
            update_effect_controls()

        effect_combo.currentIndexChanged.connect(on_effect_changed)
        update_effect_controls()

        effect_fields = [
            create_field("特效", effect_combo, self),
            create_field("底色不透明度", opacity_control, self),
            create_field("模糊程度", blur_control, self),
            create_field("组件不透明度", surface_opacity_control, self),
        ]

        rtl_switch = Shad.ShadSwitch(self)
        rtl_switch.setChecked(
            QGuiApplication.layoutDirection() == Qt.LayoutDirection.RightToLeft
        )

        def on_rtl_toggled(checked):
            QGuiApplication.setLayoutDirection(
                Qt.LayoutDirection.RightToLeft
                if checked
                else Qt.LayoutDirection.LeftToRight
            )

        rtl_switch.toggled.connect(on_rtl_toggled)

        collapsible_index = -1
        if sidebar is not None:
            if sidebar.getCollapsible() == Collapsible.Icon:
                collapsible_index = 0
            elif sidebar.getCollapsible() == Collapsible.Offcanvas:
                collapsible_index = 1

        def on_collapsible_selected(index):
            if sidebar is not None:
                sidebar.setCollapsible(
                    Collapsible.Icon if index == 0 else Collapsible.Offcanvas
                )

        collapsible_group = create_choice_group(
            ("图标", "完全隐藏"), collapsible_index, self, on_collapsible_selected
        )

        exclusive_switch = Shad.ShadSwitch(self)
        if sidebar is not None:
            exclusive_switch.setChecked(sidebar.isSubMenuExclusive())
            exclusive_switch.toggled.connect(sidebar.setSubMenuExclusive)

        layout_fields = [
            create_field("从右到左布局", rtl_switch, self),
            create_field("侧栏收起方式", collapsible_group, self),
            create_field("只展开一个分类", exclusive_switch, self),
        ]

        toast_position_combo = None
        if toaster is not None:
            toast_position_combo = create_combo_box(
                TOAST_POSITION_NAMES, int(toaster.getPosition()), self
            )

            def on_toast_position_changed(index):
                if index < 0:
                    return
                toaster.setPosition(Position(index))
                toaster.add("提示位置已更改", "之后的提示显示在这里")

            toast_position_combo.currentIndexChanged.connect(on_toast_position_changed)
        notification_fields = (
            [create_field("提示位置", toast_position_combo, self)]
            if toast_position_combo is not None
            else []
        )

        transition_index = (
            int(theme.getPageTransitionStyle()) + 1 if theme.isPageTransitionEnabled() else 0
        )

        def on_transition_selected(index):
            theme.setPageTransitionEnabled(index > 0)
            if index > 0:
                theme.setPageTransitionStyle(PageTransitionStyle(index - 1))

        transition_group = create_choice_group(
            ("关闭", "淡入淡出", "滑入"), transition_index, self, on_transition_selected
        )
        duration_slider = create_value_slider(
            theme.getPageTransitionDuration(),
            MAX_TRANSITION_DURATION,
            TRANSITION_DURATION_STEP,
            self,
            duration_text,
            theme.setPageTransitionDuration,
        )
        indicator_slider = create_value_slider(
            sidebar.getIndicatorDuration() if sidebar is not None else 0,
            MAX_TRANSITION_DURATION,
            TRANSITION_DURATION_STEP,
            self,
            duration_text,
            sidebar.setIndicatorDuration if sidebar is not None else (lambda _value: None),
        )
        animation_fields = [
            create_field("页面切换", transition_group, self),
            create_field("切换时长", duration_slider, self),
            create_field("侧栏指示条", indicator_slider, self),
        ]

        section_grid = QGridLayout()
        section_grid.setContentsMargins(0, 0, 0, 0)
        section_grid.setHorizontalSpacing(COLUMN_GAP)
        section_grid.setVerticalSpacing(SECTION_GAP)
        section_grid.setColumnStretch(0, 1)
        section_grid.setColumnStretch(1, 1)
        section_grid.addWidget(
            create_section("外观", appearance_fields, self), 0, 0, Qt.AlignmentFlag.AlignTop
        )
        section_grid.addWidget(
            create_section("动画", animation_fields, self), 0, 1, Qt.AlignmentFlag.AlignTop
        )
        section_grid.addWidget(
            create_section("布局", layout_fields, self), 1, 0, Qt.AlignmentFlag.AlignTop
        )
        section_grid.addWidget(
            create_section("窗口特效", effect_fields, self), 1, 1, Qt.AlignmentFlag.AlignTop
        )
        if notification_fields:
            section_grid.addWidget(
                create_section("通知", notification_fields, self),
                2,
                0,
                Qt.AlignmentFlag.AlignTop,
            )
        self.contentLayout().addLayout(section_grid)
        keep(section_grid)

        done_button = Shad.ShadButton("完成", Shad.ShadButtonType.Variant.Default, self)
        done_button.setDefault(True)
        done_button.clicked.connect(self.accept)
        self.footerLayout().addWidget(done_button)
