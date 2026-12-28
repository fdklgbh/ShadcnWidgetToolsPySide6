"""回归检查：公共导航壳的独立用法，以及示例主窗口通过它切换页面。

在仓库根目录运行（真实 Qt，不访问网络）：
    python scripts/check_navigation_interface.py

覆盖场景：侧栏分组 / 分类 / 页面直接挂接；零参页面工厂；按钮、品牌与面包屑；
currentChanged 只在路由变化时发出；错误路由的输入校验；109 页示例的路由映射；
语言重建后保持当前路由；主题切换后不丢当前页。
"""
from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from shiboken6 import isValid
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget

app = QApplication(sys.argv[:1])
from example import app as app_module
from example import i18n
from example.pages.settings_dialog import ThemeMode
from example.shell import MainWindow
from shadcn.bootstrap import load

app_module._configure_application(app)
S = load()
from shadcn.navigation import NavigationInterface

results = []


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
    for _ in range(4):
        app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    for _ in range(4):
        app.processEvents()


def page_with_label(text):
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.addWidget(QLabel(text, page))
    return page


def breadcrumb_texts(nav):
    return [nav.breadcrumb.getItemText(i) for i in range(nav.breadcrumb.count())]


def expect_error(error_type, fn):
    try:
        fn()
    except error_type:
        return
    raise AssertionError("应该抛出 %s" % error_type.__name__)


@case("standalone navigation in a plain QMainWindow: pages, categories, clicks and breadcrumbs")
def check_standalone():
    host = QMainWindow()
    nav = NavigationInterface(
        brand="Admin Console",
        brand_icon="House",
        brand_description="team workspace",
        home_label="Overview",
    )
    host.setCentralWidget(nav)
    host.resize(960, 640)
    host.show()
    settle()
    assert nav.brand_button is not None and nav.brand_button.text() == "Admin Console"
    assert nav.current_route is None and nav.current_page is None and nav.routes == ()
    assert nav.page_stack.count() == 0 and breadcrumb_texts(nav) == []

    seen = []
    nav.currentChanged.connect(seen.append)
    nav.add_group("start", "Start")
    factory_calls = []
    def make_dashboard():
        factory_calls.append(1)
        return page_with_label("Dashboard")
    nav.add_item("dashboard", "Dashboard", make_dashboard, group="start", icon="House")
    assert len(factory_calls) == 1, "工厂应在 add_item 时立即调用一次"
    dashboard = nav.page("dashboard")
    nav.add_group("work", "Work")
    nav.add_category("reports", "Reports", group="work", icon="Settings")
    daily = page_with_label("Daily")
    nav.add_item("daily", "Daily", daily, parent="reports")
    nav.add_item("weekly", "Weekly", lambda: page_with_label("Weekly"), parent="reports", icon="Bell")
    nav.add_item("help", "Help", page_with_label("Help"), group="work")
    assert len(factory_calls) == 1
    assert nav.routes == ("dashboard", "daily", "weekly", "help")
    assert tuple(nav.pages) == (dashboard, daily, nav.page("weekly"), nav.page("help"))
    assert nav.page_stack.count() == 4 and seen == []
    assert nav.route_for_button(object()) is None and nav.route_at(999) is None

    nav.set_home("dashboard")
    assert nav.current_route is None, "仅设置首页不应切页"
    nav.switch_to("dashboard")
    settle()
    assert seen == ["dashboard"]
    assert nav.current_route == "dashboard" and nav.current_page is dashboard
    assert nav.page_stack.currentWidget() is dashboard
    assert nav.sidebar.getActiveButton() is nav.button("dashboard")
    assert breadcrumb_texts(nav) == ["Overview"]
    nav.switch_to("dashboard")
    assert seen == ["dashboard"], "重复进入同一路由不应再发 currentChanged"
    assert nav.page_stack.currentIndex() == nav.page_stack.indexOf(dashboard)

    for route in nav.routes:
        index = nav.page_stack.indexOf(nav.page(route))
        assert nav.route_for_button(nav.button(route)) == route
        assert nav.route_at(index) == route, (route, index, nav.route_at(index))
    assert nav.route_at(nav.page_stack.count()) is None

    nav.switch_to("daily")
    settle()
    assert seen[-1] == "daily" and nav.current_page is daily
    assert breadcrumb_texts(nav) == ["Overview", "Reports", "Daily"]
    assert nav.sidebar.getActiveButton() is nav.button("daily")
    category = nav.category_button("reports")
    assert category.isSubMenuExpanded()

    # 从另一个分组用 switch_to 回到分类子页时，要主动展开所属分类。
    nav.switch_to("help")
    settle()
    assert breadcrumb_texts(nav) == ["Overview", "Help"], breadcrumb_texts(nav)
    category.setSubMenuExpanded(False)
    nav.switch_to("weekly")
    settle()
    assert category.isSubMenuExpanded(), "switch_to 应展开目标页所属分类"
    assert breadcrumb_texts(nav) == ["Overview", "Reports", "Weekly"]

    # 真实按钮点击走 ShadSidebar.itemActivated，而不是调用 switch_to。
    nav.button("daily").click()
    settle()
    assert nav.current_route == "daily" and nav.current_page is daily and seen[-1] == "daily"
    assert nav.sidebar.getActiveButton() is nav.button("daily")
    assert breadcrumb_texts(nav) == ["Overview", "Reports", "Daily"]

    # 面包屑中段只展开分类、不切页；根段和品牌按钮都回首页。
    category.setSubMenuExpanded(False)
    count = len(seen)
    nav.breadcrumb.linkClicked.emit(1)
    settle()
    assert category.isSubMenuExpanded() and nav.current_route == "daily" and len(seen) == count
    nav.breadcrumb.linkClicked.emit(0)
    settle()
    assert nav.current_route == "dashboard" and len(seen) == count + 1
    assert breadcrumb_texts(nav) == ["Overview"]
    nav.switch_to("help")
    nav.brand_button.click()
    settle()
    assert nav.current_route == "dashboard" and nav.current_page is dashboard
    assert seen[-1] == "dashboard"
    assert nav.sidebar.getActiveButton() is nav.button("dashboard")

    host.close()
    settle()


@case("invalid keys, containers, pages and icons are rejected without breaking existing routes")
def check_validation():
    host = QWidget()
    nav = NavigationInterface(host)
    nav.resize(800, 480)
    host.show()
    settle()
    assert nav.brand_button is None
    expect_error(ValueError, lambda: nav.add_group(""))
    expect_error(ValueError, lambda: nav.add_group(123))
    nav.add_group("g")
    expect_error(ValueError, lambda: nav.add_group("g"))
    nav.add_category("c", "Category", group="g")
    expect_error(ValueError, lambda: nav.add_category("c", "Again", group="g"))
    expect_error(ValueError, lambda: nav.add_category("", "Blank", group="g"))
    expect_error(KeyError, lambda: nav.add_category("x", "X", group="missing"))
    expect_error(ValueError, lambda: nav.add_category("x", "X", group="g", icon="NotAnIcon"))
    expect_error(ValueError, lambda: nav.add_item("", "Blank", page_with_label("x"), group="g"))
    first_button = page_with_label("first")
    nav.add_item("first", "First", first_button, group="g", icon="House")
    expect_error(ValueError, lambda: nav.add_item("first", "Duplicate", page_with_label("x"), group="g"))
    expect_error(ValueError, lambda: nav.add_item("both", "Both", page_with_label("x"), group="g", parent="c"))
    expect_error(ValueError, lambda: nav.add_item("neither", "None", page_with_label("x")))
    expect_error(KeyError, lambda: nav.add_item("a", "A", page_with_label("x"), group="missing"))
    expect_error(KeyError, lambda: nav.add_item("a", "A", page_with_label("x"), parent="missing"))
    expect_error(ValueError, lambda: nav.add_item("bad-icon", "Bad", page_with_label("x"), group="g", icon="NoSuchIcon"))
    expect_error(TypeError, lambda: nav.add_item("bad-page", "Bad", object(), group="g"))
    expect_error(TypeError, lambda: nav.add_item("bad-factory", "Bad", lambda: 42, group="g"))
    failed = []
    def broken_factory():
        failed.append(1)
        raise RuntimeError("factory failed")
    expect_error(RuntimeError, lambda: nav.add_item("broken", "Broken", broken_factory, group="g"))
    assert failed == [1]
    assert nav.routes == ("first",) and nav.page_stack.count() == 1
    nav.switch_to("first")
    for bad in ("neither", "both", "a", "bad-icon", "bad-page", "bad-factory", "broken"):
        assert bad not in nav.routes
    expect_error(KeyError, lambda: nav.switch_to("missing"))
    expect_error(KeyError, lambda: nav.page("missing"))
    expect_error(KeyError, lambda: nav.button("missing"))
    expect_error(KeyError, lambda: nav.set_home("missing"))
    expect_error(KeyError, lambda: nav.category_button("missing"))
    assert nav.current_route == "first" and nav.current_page is first_button
    host.close()
    settle()


@case("MainWindow maps all 109 pages through the public router and survives language/theme changes")
def check_window_integration():
    window = MainWindow()
    window.show()
    window.resize(1200, 820)
    settle()
    nav = window._navigation
    assert isinstance(nav, NavigationInterface)
    sidebar_demo = window._sidebar_demo_page
    sidebar_route = next(route for route in nav.routes if nav.page(route) is sidebar_demo)
    assert sidebar_route == "navigation.sidebar_page"
    assert len(nav.routes) == len(set(nav.routes)) == nav.page_stack.count() == 109
    assert len(window._pages) == 109 and all(isValid(page) for page in window._pages)
    assert list(nav.pages) == window._pages
    assert window._home_route == "home_page" and nav.current_route == "home_page"
    assert nav.current_page is window._home_page and window._home_button is nav.button("home_page")
    assert window._sidebar.getActiveButton() is window._home_button
    assert breadcrumb_texts(nav) == ["首页"]
    assert window._sidebar_layout.isShortcutEnabled()
    for route in nav.routes:
        page = nav.page(route)
        button = nav.button(route)
        index = nav.page_stack.indexOf(page)
        assert window._page_indexes[button] == index and window._index_pages[index] is page
        assert window._page_stack.currentIndex() >= 0

    seen = []
    nav.currentChanged.connect(seen.append)
    target = "actions.button_page"
    nav.switch_to(target)
    settle()
    assert nav.current_route == target and nav.current_page is window._index_pages[nav.page_stack.currentIndex()]
    assert nav.page_stack.currentWidget() is nav.current_page
    assert seen == [target] and window._sidebar.getActiveButton() is nav.button(target)
    assert breadcrumb_texts(nav) == ["首页", "按钮与操作", "按钮"]
    assert window._sidebar_layout.isShortcutEnabled()
    nav.button("actions.toggle_page").click()
    settle()
    assert nav.current_route == "actions.toggle_page" and len(seen) == 2, (nav.current_route, seen)
    assert window._sidebar.getActiveButton() is nav.button(nav.current_route)
    active = nav.current_route
    active_title = type(nav.current_page).__name__
    nav.switch_to(sidebar_route)
    settle()
    assert nav.current_route == sidebar_route
    assert not window._sidebar_layout.isShortcutEnabled(), "导航与布局演示页应释放侧栏快捷键"
    nav.switch_to(active)
    settle()
    assert window._sidebar_layout.isShortcutEnabled()
    assert nav.current_route == active and type(nav.current_page).__name__ == active_title

    # 通过应用的切语言入口重建，而不是手工创建第二套导航。
    assert i18n.set_language("en") is True
    window.reload_for_language()
    settle()
    rebuilt = window._navigation
    assert isinstance(rebuilt, NavigationInterface) and rebuilt is not nav
    assert len(rebuilt.routes) == 109 and rebuilt.page_stack.count() == 109
    assert rebuilt.current_route == active and rebuilt.current_page is rebuilt.page(active)
    assert rebuilt.sidebar.getActiveButton() is rebuilt.button(active)
    assert breadcrumb_texts(rebuilt)[0] == i18n.tr("首页") != "首页", breadcrumb_texts(rebuilt)
    assert len(breadcrumb_texts(rebuilt)) == 3, breadcrumb_texts(rebuilt)
    assert len(window._pages) == 109 and all(isValid(page) for page in window._pages)
    assert window._sidebar.getActiveButton() is rebuilt.button(active)
    assert i18n.set_language("zh_CN") is True
    window.reload_for_language()
    settle()
    rebuilt = window._navigation
    assert rebuilt.current_route == active and type(rebuilt.current_page).__name__ == active_title
    assert window._sidebar_layout.isShortcutEnabled()

    # 在非首页路由下切主题：只更新样式，导航不应被重建或跳回首页。
    theme = S.ShadTheme.getInstance()
    original_follow = bool(theme.isFollowSystemTheme())
    original_mode = theme.getThemeMode()
    page_before = rebuilt.current_page
    try:
        theme.setFollowSystemTheme(False)
        for mode, dark in ((ThemeMode.Dark, True), (ThemeMode.Light, False)):
            theme.setThemeMode(mode)
            settle()
            assert theme.isDark() == dark, (mode, theme.isDark())
            assert window._navigation is rebuilt, "切主题不应重建导航"
            assert rebuilt.current_route == active and rebuilt.current_page is page_before
            assert isValid(page_before) and rebuilt.page_stack.currentWidget() is page_before
            assert rebuilt.sidebar.getActiveButton() is rebuilt.button(active)
    finally:
        if original_follow:
            theme.setThemeMode(original_mode)
            theme.setFollowSystemTheme(True)
        else:
            theme.setFollowSystemTheme(False)
            theme.setThemeMode(original_mode)
        settle()
    assert bool(theme.isFollowSystemTheme()) == original_follow and theme.getThemeMode() == original_mode
    assert window._navigation is rebuilt and rebuilt.current_page is page_before
    window.close()
    settle()


def main():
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
