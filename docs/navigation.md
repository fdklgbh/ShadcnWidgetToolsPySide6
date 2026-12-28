# 可复用导航：NavigationInterface

`shadcn.navigation.NavigationInterface` 是从参考主窗口拆出的**导航控件**：左侧分组 / 分类 / 子菜单、顶栏、面包屑和页面栈。它是普通 `QWidget`，可以放进 `QMainWindow`、`ShadWindow` 或任何容器；不负责主窗口标题栏、主题、设置、用户菜单、多语言重载，也不读取示例页注册表。

> 组件库本身只提供 `ShadSidebar`、`ShadSidebarLayout`、`ShadBreadcrumb`、`ShadStackedWidget` 等积木。这个类是 Python 参考应用组织这些积木的一层公共封装；没有对应的 C++ `ShadNavigationInterface` 类。

## 最小用法

先创建 `QApplication`，再导入并创建导航。下面的页面只是普通 `QLabel`，不依赖示例应用：

```python
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow

app = QApplication([])
from shadcn.navigation import NavigationInterface

window = QMainWindow()
nav = NavigationInterface(brand="管理后台", brand_icon="House", brand_description="本地控制台")
window.setCentralWidget(nav)

nav.add_group("start", "开始")
nav.add_item("overview", "概览", QLabel("欢迎页"), group="start", icon="House")

nav.add_group("manage", "管理")
nav.add_category("system", "系统", group="manage", icon="Settings")
assets = QLabel("这里放你的业务页面")
nav.add_item("assets", "资源", assets, parent="system")
nav.add_item("members", "成员", lambda: QLabel("成员页"), parent="system")

nav.set_home("overview")
nav.switch_to("overview")
nav.currentChanged.connect(lambda route: print("当前页面:", route))
window.resize(960, 640)
window.show()
app.exec()
```

页面直接传 `QWidget`，或传**零参工厂**；工厂在 `add_item` 时立即调用一次并返回 `QWidget`。传入的组件须为 `QWidget`（或其子类）。创建页面的父对象交给页面栈管理即可。

## 构建

| 方法 | 说明 |
| --- | --- |
| `add_group(key, title="")` | 按顺序向侧栏添加分组。`key` 仅用于之后的引用，不显示给用户；`title` 可省略（只有图标的分组）。 |
| `add_category(key, title, *, group, icon=None)` | 在已有 `group` 中加可展开、可折叠的分类。分类本身不是路由，没有页面。 |
| `add_item(key, title, page, *, icon=None, group=None, parent=None)` | 添加页面并注册路由。`group=` 直接挂在侧栏分组下，`parent=` 挂在分类子菜单下，二者必须且只能给一个。 |
| `set_home(route)` | 设置首页路由。`brand` 按钮点击后回首页；面包屑非首页路径以 `home_label` 开头。不自动切页。 |
| `switch_to(route)` | 切到页面：设页面栈当前页、选中侧栏按钮、展开其所属分类、刷新面包屑；路由实际改变时发出 `currentChanged(route)`。 |

`key` 必须是非空字符串；同类 key 不能重复（分组、分类、路由各自一个命名空间）。分组须先于分类创建，分类须先于它的页面创建。构造后尚未 `switch_to` 时 `current_route` / `current_page` 为 `None`。

`icon` 可传 `ShadIconType.IconName` 枚举、图标名字符串（如 `"House"`、`"Settings"`）或 `None`（无图标）。未知图标名抛 `ValueError`；未知分组、分类或路由抛 `KeyError`；重复 key 或同时给出/省略 `group=` 与 `parent=` 抛 `ValueError`；页面或工厂返回值不是 `QWidget` 抛 `TypeError`。给 `page` 的工厂抛出的异常会原样传播。

## 查询与宿主控件

| 成员 | 说明 |
| --- | --- |
| `current_route` | 当前路由；未切过页时为 `None`。 |
| `current_page` | 当前页 `QWidget`；未切过页时为 `None`。 |
| `routes` / `pages` | 按注册顺序的只读元组（`tuple[str, ...]` / `tuple[QWidget, ...]`）。 |
| `page(route)` / `button(route)` | 取注册的页面或对应的侧栏按钮；未知路由 `KeyError`。 |
| `category_button(key)` | 取分类按钮（例如调用库的 `setSubMenuExpanded`）；未知分类 `KeyError`。 |
| `route_for_button(button)` / `route_at(index)` | 从侧栏按钮或 `page_stack` 索引反查路由；查不到为 `None`。 |
| `currentChanged(str)` | Qt 信号；只在当前路由真的改变时发出，重复切到同一路由不会再次发出。鼠标点侧栏、点品牌回首页、通过 `switch_to` 切页都走同一套状态更新。 |
| `sidebar`, `sidebar_layout`, `header`, `breadcrumb`, `page_stack`, `brand_button` | 直接公开的组件，可用于额外配置或挂载。未设 `brand` 时 `brand_button` 为 `None`。 |

`brand`（文字）、`brand_icon`、`brand_description`、`home_label` 是构造参数，默认不创建品牌按钮，`home_label="首页"`。品牌按钮不参与路由选中；只有设置了 `set_home(...)` 才响应点击。未设首页时，面包屑仅显示当前分类 / 页面标题。面包屑根项回到首页；点击当前页所属分类项只会展开该分类，不会切页。

当前 API 用于**启动时组装导航**（增加分组、分类、页面），没有运行期移除、重排或替换页面的方法。需要承载应用自己的页面时，在每个页面内部组合业务控件即可；需要增删页面最好在重建导航时完成。

## 与参考应用的关系

`shell.MainWindow` 现在也使用这个类：为 109 个演示页注册 `route = spec.module`（例如 `"home_page"`、`"actions.button_page"`、`"navigation.sidebar_page"`），首页是 `"home_page"`。`shell` 保留 `_home_button`、`_page_indexes`、`_index_pages`、`_pages`、`_category_pages`、`_sidebar_layout` 等旧映射供示例和回归使用；新代码只需使用 `NavigationInterface` 的公开 API。

- 参考应用的 `MainWindow.reload_for_language()` 会重建整个导航，重建后恢复原来的 `current_route`；独立的 `NavigationInterface` 不会自动重建，也不调用 i18n 或主题设置。
- 演示页仍有自己的主题监听和内容；`NavigationInterface` 只保留导航状态。切换主题不会销毁它，当前路由和当前页不变。
- 导航没有配置存档。应用的语言、主题、首页、侧栏宽度等也不会跨进程保存；需要持久化时由宿主应用自行保存这些选择，再在启动时设置。

回归脚本 `scripts/check_navigation_interface.py` 在真实 Qt 中验证独立导航（普通 `QMainWindow` 宿主）、输入校验、109 页路由映射、点击/面包屑、语言重建与主题切换：

```powershell
uv run python scripts/check_navigation_interface.py
```
