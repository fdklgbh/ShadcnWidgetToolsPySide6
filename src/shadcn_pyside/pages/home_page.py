"""首页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/HomePage.cpp。"""

import ctypes
import os
import sys

from PySide6.QtCore import QLocale, QSysInfo, Qt, QUrl, qVersion
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import Shad, add_to_grid, grid_widget
from shadcn_pyside.pages.example import ExamplePage

I = Shad.ShadIconType
REPOSITORY_URL = "https://github.com/RainbowCandyX/ShadcnWidgetTools"


def physical_memory_bytes():
    """系统物理内存字节数，无法获取时返回 0。"""
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullTotalPhys)
        return 0
    try:
        return os_sysconf_pages()
    except Exception:
        return 0


def os_sysconf_pages():
    import os

    pages = os.sysconf("SC_PHYS_PAGES")
    page_size = os.sysconf("SC_PAGE_SIZE")
    if pages > 0 and page_size > 0:
        return pages * page_size
    return 0


def memory_text():
    total = physical_memory_bytes()
    if total <= 0:
        return "未知"
    try:
        return QLocale.c().formattedDataSize(total, 0, QLocale.DataSizeFormat.DataSizeTraditionalFormat)
    except Exception:
        return "%.1f GiB" % (total / (1024.0**3))


def gpu_renderer_name():
    """渲染器名称，无法获取时返回空串；创建 OpenGL 上下文较慢，只在构造时查询一次。"""
    try:
        from PySide6.QtGui import QOffscreenSurface, QOpenGLContext

        surface = QOffscreenSurface()
        surface.create()
        context = QOpenGLContext()
        if not context.create() or not context.makeCurrent(surface):
            return ""
        functions = context.functions()
        renderer = functions.glGetString(0x1F01) if functions is not None else None
        # PySide6 已经把 glGetString 的返回值转成 str（C++ 版是 const GLubyte*）
        name = renderer if isinstance(renderer, str) else (renderer.decode("latin-1", "ignore") if renderer else "")
        context.doneCurrent()
        return name
    except Exception as error:
        if os.environ.get("SHADCN_DEBUG"):
            import traceback

            traceback.print_exc()
        return ""


def gpu_text(renderer_name):
    return renderer_name or "未知"


def screen_text():
    screen = QGuiApplication.primaryScreen()
    if screen is None:
        return "未知"
    size = screen.size()
    return "%d × %d，缩放 %s" % (size.width(), size.height(), screen.devicePixelRatio())


def create_feature_item(icon, title, description, parent):
    """FeatureItem：描边样式、带媒体图标的信息条目。"""
    item = Shad.ShadItem(parent)
    item.setVariant(Shad.ShadItemType.Variant.Outline)
    item.setMediaIcon(icon)
    item.setTitle(title)
    item.setDescription(description)
    return item


class HomePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("首页", "shadcn/ui 风格的 Qt 6 Widgets 组件库。", parent)

        repository_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        repository_button.setButtonSize(Shad.ShadButtonType.Size.IconSmall)
        # Lucide 字体无品牌图标，Github 没有字形
        repository_button.setShadIcon(I.ExternalLink)
        repository_button.setToolTip("GitHub：%s" % REPOSITORY_URL)
        repository_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(REPOSITORY_URL)))
        self.add_description_widget(repository_button)

        feature_card = self.add_section("特性", "对齐 shadcn/ui v4")
        feature_grid = grid_widget(2, 12)
        feature_layout = feature_grid.layout()
        add_to_grid(feature_layout, create_feature_item(I.Palette, "主题", "五种基色，亮暗模式即时切换", feature_grid))
        add_to_grid(feature_layout, create_feature_item(I.Blocks, "图标", "内置 Lucide 图标字体", feature_grid))
        add_to_grid(feature_layout, create_feature_item(I.Languages, "RTL", "跟随 layoutDirection 整体镜像", feature_grid))
        add_to_grid(feature_layout, create_feature_item(I.AppWindow, "自绘窗口", "ShadWindow 与 ShadDialog 自绘标题栏", feature_grid))
        self.add_stretch_item(feature_card, feature_grid)

        system_card = self.add_section("系统信息", "当前运行环境")
        system_grid = grid_widget(2, 12)
        system_layout = system_grid.layout()
        renderer_name = gpu_renderer_name()
        add_to_grid(system_layout, create_feature_item(I.Monitor, "操作系统", QSysInfo.prettyProductName(), system_grid))
        add_to_grid(system_layout, create_feature_item(I.Terminal, "内核", "%s %s" % (QSysInfo.kernelType(), QSysInfo.kernelVersion()), system_grid))
        add_to_grid(system_layout, create_feature_item(I.Cpu, "处理器架构", QSysInfo.currentCpuArchitecture(), system_grid))
        add_to_grid(system_layout, create_feature_item(I.MemoryStick, "内存", memory_text(), system_grid))
        add_to_grid(system_layout, create_feature_item(I.Gpu, "GPU", gpu_text(renderer_name), system_grid))
        add_to_grid(system_layout, create_feature_item(I.Layers, "Qt 版本", qVersion(), system_grid))
        add_to_grid(system_layout, create_feature_item(I.Laptop, "主屏幕", screen_text(), system_grid))
        add_to_grid(system_layout, create_feature_item(I.Globe, "系统语言", QLocale.system().name(), system_grid))
        self.add_stretch_item(system_card, system_grid)

        category_card = self.add_section("组件", "点击打开第一个演示页")
        self._category_grid = grid_widget(2, 12)
        self._category_layout = self._category_grid.layout()
        self.add_stretch_item(category_card, self._category_grid)

    def add_category_item(self, icon, name, page_titles):
        """组件分类卡片：标题是分类名，说明是它下面所有演示页标题的列表。"""
        item = Shad.ShadItem(self._category_grid)
        titles = list(page_titles)
        item.setVariant(Shad.ShadItemType.Variant.Outline)
        item.setMediaIcon(icon)
        item.setTitle(name)
        item.setDescription("、".join(titles))
        item.setToolTip("共 %d 个演示页" % len(titles))
        item.setClickable(True)
        add_to_grid(self._category_layout, item, 2)
        return item
