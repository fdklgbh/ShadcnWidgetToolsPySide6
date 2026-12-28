"""回归检查：反复切换语言、切换主题后，设置对话框文字与生命周期保持正确。

在仓库根目录运行（真实 Qt，不访问网络）：
    python scripts/check_language_switching.py

覆盖场景：语言来回切换时，已关闭旧对话框的延迟 destroyed 信号不得清掉新对话框引用；
所有五种界面语言往返；主题模式来回切换；手动关闭后引用清理与重新打开。
"""
from __future__ import annotations

import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from shiboken6 import isValid
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

app = QApplication(sys.argv[:1])
from example import app as app_module
from example import i18n
from shadcn.bootstrap import load

app_module._configure_application(app)
S = load()
from example.shell import MainWindow

# 源串是简体中文；其余语言要求标题、说明、分区标题和按钮确实换成对应译文。
EXPECTED = {
    "zh_CN": ("设置", "修改后立即生效。", "外观", "完成"),
    "zh_TW": ("設定", "修改後立即生效。", "外觀", "完成"),
    "en": ("Settings", "Changes take effect immediately.", "Appearance", "Done"),
    "ja": ("設定", "変更は直ちに反映されます。", "外観", "完了"),
    "ko": ("설정", "변경 사항이 즉시 적용됩니다.", "모양", "완료"),
}

results = []
window = None
active_dialog = None


def case(name):
    def decorate(fn):
        try:
            fn()
        except Exception as error:
            results.append((name, False))
            print("FAIL", name, repr(error), flush=True)
            traceback.print_exc()
        else:
            results.append((name, True))
            print("PASS", name, flush=True)
        return fn
    return decorate


def settle():
    """处理重入中排队的删除事件，再给重绘/主题通知一次机会。"""
    for _ in range(4):
        app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    for _ in range(4):
        app.processEvents()


def dialog_texts(dialog):
    values = set()
    for widget in dialog.findChildren(QWidget):
        for method in ("text", "getTitle", "getDescription", "getLabel", "getLegend", "getText"):
            accessor = getattr(widget, method, None)
            if not callable(accessor):
                continue
            try:
                value = accessor()
            except Exception:
                continue
            if isinstance(value, str) and value:
                values.add(value)
    return values


def wait_until_destroyed(wrapper, timeout_ms=2000):
    """ShadDialog 关闭有约 100ms 的退场动画；等动画结束并真正删除对象。"""
    deadline = time.monotonic() + timeout_ms / 1000.0
    while isValid(wrapper) and time.monotonic() < deadline:
        QTest.qWait(10)
    settle()
    assert not isValid(wrapper), "对话框在时限内未销毁"


def language_combo(dialog):
    names = [name for _code, name in i18n.LANGUAGES]
    matches = [
        combo for combo in dialog.findChildren(S.ShadComboBox)
        if [combo.itemText(i) for i in range(combo.count())] == names
    ]
    assert len(matches) == 1, matches
    return matches[0]


def assert_dialog_language(dialog, code):
    assert i18n.current() == code
    assert dialog is not None and isValid(dialog) and dialog.isVisible()
    title, description, appearance, done = EXPECTED[code]
    assert dialog.getTitle() == title, (code, dialog.getTitle())
    assert dialog.getDescription() == description, (code, dialog.getDescription())
    combo = language_combo(dialog)
    assert combo.currentIndex() == i18n.current_index(), (code, combo.currentIndex())
    assert combo.currentText() == i18n.language_name(code), (code, combo.currentText())
    texts = dialog_texts(dialog)
    assert appearance in texts, (code, appearance, sorted(texts))
    assert done in texts, (code, done)


def choice_group(dialog, texts):
    for group in dialog.findChildren(S.ShadToggleGroup):
        labels = tuple(group.itemAt(i).text() for i in range(group.count()))
        if labels == texts:
            return group
    raise AssertionError("未找到选项组: %r" % (texts,))


@case("language round trips keep the active settings dialog in the selected language")
def check_language_round_trips():
    global window, active_dialog
    window = MainWindow()
    window.show()
    window.resize(1200, 820)
    settle()
    dialog = window._open_settings()
    settle()
    active_dialog = dialog
    assert_dialog_language(dialog, "zh_CN")
    for code in ("zh_TW", "zh_CN", "zh_TW", "zh_CN", "en", "ja", "ko", "zh_CN"):
        old = dialog
        geometry = old.geometry()
        combo = language_combo(old)
        target = [item for item, _name in i18n.LANGUAGES].index(code)
        combo.setCurrentIndex(target)
        settle()
        wait_until_destroyed(old)
        dialog = window._settings_dialog
        assert dialog is not None, (code, "新对话框引用被旧对话框销毁信号清掉")
        assert dialog is not old, code
        assert dialog.geometry() == geometry, (code, geometry, dialog.geometry())
        assert_dialog_language(dialog, code)
        assert len([item for item in window._pages if isValid(item)]) == len(window._pages) == 109
        active_dialog = dialog


@case("theme changes preserve the dialog, its reference and the current language")
def check_theme_changes():
    dialog = window._settings_dialog
    assert dialog is active_dialog and isValid(dialog) and dialog.isVisible()
    theme = S.ShadTheme.getInstance()
    original_follow = bool(theme.isFollowSystemTheme())
    original_mode = theme.getThemeMode()
    group = choice_group(dialog, ("浅色", "深色", "跟随系统"))
    pages = {type(page).__name__: page for page in window._pages}
    signature = pages["SignaturePadPage"]
    avatar = pages["AvatarPage"]
    watermark = pages["WatermarkPage"]
    observed_borders = set()
    observed_badges = set()
    observed_images = set()
    try:
        cases = ((1, True, False), (0, False, False), (2, None, True), (0, False, False), (1, True, False), (0, False, False))
        for index, expected_dark, expected_follow in cases:
            group.setCurrentIndex(index)
            settle()
            assert theme.isFollowSystemTheme() == expected_follow, (index, theme.isFollowSystemTheme())
            if expected_dark is not None:
                assert theme.isDark() == expected_dark, (index, theme.isDark())
            assert window._settings_dialog is dialog, (index, "主题切换不应重建或丢失对话框引用")
            assert_dialog_language(dialog, "zh_CN")
            assert S.ShadTheme.getInstance().isDark() == theme.isDark()
            # 页面里的主题监听也必须随主题更新，而不只是全局状态变化。
            border = theme.getColor(S.ShadThemeType.Border).name()
            assert ("1px solid %s" % border) in signature._preview_label.styleSheet()
            expected_badge = QColor(0x16, 0x65, 0x34) if theme.isDark() else QColor(0x16, 0xA3, 0x4A)
            assert avatar._online_avatar.getBadgeColor().name() == expected_badge.name()
            expected_image = S.ShadIcon.pixmap(
                S.ShadIconType.IconName.Package,
                theme.getColor(S.ShadThemeType.ThemeColor.Foreground),
                40,
                2.0,
            ).toImage()
            assert watermark._image_watermark.getImage() == expected_image, index
            observed_borders.add(border)
            observed_badges.add(expected_badge.name())
            observed_images.add(expected_image.cacheKey())
    finally:
        if original_follow:
            theme.setThemeMode(original_mode)
            theme.setFollowSystemTheme(True)
        else:
            theme.setFollowSystemTheme(False)
            theme.setThemeMode(original_mode)
        settle()
    assert len(observed_borders) >= 2 and len(observed_badges) >= 2 and len(observed_images) >= 2, (
        observed_borders, observed_badges, observed_images,
    )
    assert theme.isFollowSystemTheme() == original_follow
    assert theme.getThemeMode() == original_mode
    assert window._settings_dialog is dialog and isValid(dialog)
    assert_dialog_language(dialog, "zh_CN")


@case("closing the dialog clears tracking and reopening works")
def check_close_and_reopen():
    global active_dialog
    dialog = window._settings_dialog
    assert dialog is active_dialog and isValid(dialog)
    dialog.close()
    wait_until_destroyed(dialog)
    settle()
    assert window._settings_dialog is None, window._settings_dialog
    reopened = window._open_settings()
    settle()
    active_dialog = reopened
    assert_dialog_language(reopened, "zh_CN")
    reopened.close()
    wait_until_destroyed(reopened)
    settle()
    assert window._settings_dialog is None, window._settings_dialog


def main():
    if window is not None and isValid(window):
        try:
            window.close()
            settle()
        except Exception:
            traceback.print_exc()
    failed = [name for name, passed in results if not passed]
    print("SUMMARY %d / %d passed; failures: %r" % (len(results) - len(failed), len(results), failed), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
